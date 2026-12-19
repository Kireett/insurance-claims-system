"""Regression tests: authentication, RBAC, audit trail, transactions and claim workflow."""
from datetime import timedelta
from decimal import Decimal
from urllib.parse import urlencode

from django.contrib.auth.hashers import make_password
from django.test import Client, TestCase
from django.utils import timezone

from user.models import AuditLog, Claim, Insurance, Policy, PolicyHolder, SysUser


class InsuranceClaimTests(TestCase):
    def setUp(self):
        self.admin = SysUser.objects.create(username="admin_test", password=make_password("AdminPass!"), is_admin=True,
                                            role=SysUser.ROLE_ADMIN, phonenumber="13800000001")
        self.adjuster = SysUser.objects.create(username="adjuster_test", password=make_password("AdjustPass!"), is_admin=False,
                                               role=SysUser.ROLE_ADJUSTER, phonenumber="13800000003")
        self.user = SysUser.objects.create(username="alice", password=make_password("AlicePass!"), is_admin=False,
                                           role=SysUser.ROLE_POLICYHOLDER, phonenumber="13800000002", policyholder_name="Alice")
        self.other = SysUser.objects.create(username="bob", password=make_password("BobPass!"), is_admin=False,
                                            role=SysUser.ROLE_POLICYHOLDER, phonenumber="13800000004", policyholder_name="Bob")
        self.product = Insurance.objects.create(name="测试医疗险", description="仅用于自动化测试", price=Decimal("365.00"),
                                                image_url="/static/test.jpg", category="医疗险", company="测试保险",
                                                duration=365, min_age=0, max_age=65)
        now = timezone.now()
        self.holder_a = PolicyHolder.objects.create(user=self.user, insurance=self.product, holder_name="Alice", holder_id_card="TEST-A", insured_name="Alice", insured_id_card="TEST-A")
        self.holder_b = PolicyHolder.objects.create(user=self.other, insurance=self.product, holder_name="Bob", holder_id_card="TEST-B", insured_name="Bob", insured_id_card="TEST-B")
        self.policy_a = Policy.objects.create(policy_number="POLALICE0001", user=self.user, insurance=self.product, policy_holder=self.holder_a,
                                               start_date=now.date(), end_date=now.date() + timedelta(days=365), premium=Decimal("365.00"), status="active")
        self.policy_b = Policy.objects.create(policy_number="POLBOB0001", user=self.other, insurance=self.product, policy_holder=self.holder_b,
                                               start_date=now.date(), end_date=now.date() + timedelta(days=365), premium=Decimal("365.00"), status="active")

    def login(self, username, password):
        return self.client.post("/user/login", {"username": username, "password": password})

    def make_claim(self, number="CLMTEST0001", user=None, policy=None, status="submitted"):
        return Claim.objects.create(claim_number=number, policy=policy or self.policy_a, user=user or self.user,
                                    claim_type="医疗理赔", incident_date=timezone.localdate(), incident_description="测试申请",
                                    amount_claimed=Decimal("100.00"), status=status)

    # Authentication & session security
    def test_password_is_hashed_and_never_returned(self):
        self.assertNotEqual(self.user.password, "AlicePass!")
        self.assertTrue(self.user.password.startswith("pbkdf2_sha256$"))
        response = self.login("alice", "AlicePass!")
        body = response.json()
        self.assertEqual(body["code"], 200)
        self.assertEqual(body["user"]["role"], "policyholder")
        self.assertNotIn("password", body["user"])
        self.assertNotIn("AlicePass!", response.content.decode())

    def test_wrong_password_is_rejected(self):
        response = self.login("alice", "wrong")
        self.assertEqual(response.json()["code"], 500)
        self.assertNotIn("user_id", self.client.session)

    def test_unauthenticated_business_api_is_401(self):
        self.assertEqual(self.client.get(f"/user/policy_list/{self.user.id}/").status_code, 401)
        self.assertEqual(self.client.post(f"/user/cancel_claim/1/").status_code, 401)

    def test_session_logout(self):
        self.assertEqual(self.login("alice", "AlicePass!").json()["code"], 200)
        self.assertEqual(self.client.post("/user/logout").json()["code"], 200)
        self.assertEqual(self.client.get(f"/user/policy_list/{self.user.id}/").status_code, 401)

    # Per-session captcha, one-time use and expiry
    def test_captcha_is_per_session_one_time(self):
        a, b = Client(), Client()
        self.assertEqual(a.get("/user/verification_code/").status_code, 200)
        self.assertEqual(b.get("/user/verification_code/").status_code, 200)
        code_a = a.session["verification_code"]
        self.assertEqual(len(code_a), 4)
        self.assertIn("verification_code_created", a.session)
        self.assertEqual(a.post("/user/verify_code/", {"verification_code": code_a}).json()["code"], 200)
        self.assertEqual(a.post("/user/verify_code/", {"verification_code": code_a}).json()["code"], 400)

    def test_expired_captcha_rejected(self):
        self.client.get("/user/verification_code/")
        code = self.client.session["verification_code"]
        session = self.client.session
        session["verification_code_created"] = 0
        session.save()
        self.assertEqual(self.client.post("/user/verify_code/", {"verification_code": code}).json()["code"], 400)

    # RBAC
    def test_admin_only_endpoints_reject_policyholder_and_adjuster(self):
        self.login("alice", "AlicePass!")
        self.assertEqual(self.client.get("/user/search/").status_code, 403)
        self.assertEqual(self.client.delete(f"/user/delete/{self.other.id}/").status_code, 403)
        self.assertTrue(SysUser.objects.filter(id=self.other.id).exists())
        self.client.post("/user/logout")
        self.login("adjuster_test", "AdjustPass!")
        self.assertEqual(self.client.get("/user/search/").status_code, 403)
        self.assertEqual(self.client.get("/user/claim/list/").json()["code"], 200)
        self.assertEqual(self.client.get("/user/audit-logs/").status_code, 403)

    def test_admin_can_list_policyholders_but_not_in_role_list(self):
        self.login("admin_test", "AdminPass!")
        rows = self.client.get("/user/search/").json()["data"]
        names = {row["username"] for row in rows}
        self.assertEqual(names, {"alice", "bob"})

    def test_policyholder_cannot_read_other_users_data(self):
        self.login("alice", "AlicePass!")
        self.assertEqual(self.client.get(f"/user/policy_list/{self.other.id}/").status_code, 403)
        self.assertEqual(self.client.get(f"/user/claim_list/{self.other.id}/").status_code, 403)
        own = self.client.get(f"/user/policy_list/{self.user.id}/").json()
        self.assertEqual([p["policy_number"] for p in own["data"]], ["POLALICE0001"])

    # Transactional purchase + audit
    def test_purchase_creates_policyholder_and_policy_and_logs(self):
        self.login("alice", "AlicePass!")
        payload = dict(user_id=self.user.id, insurance_id=self.product.id, holder_name="Alice", holder_id_card="ID-A",
                       insured_name="Alice", insured_id_card="ID-A", beneficiary_name="Alice's parent",
                       beneficiary_relationship="parent", holder_contact="13800000002", holder_address="测试地址",
                       insured_health_status="健康")
        response = self.client.post("/user/policy_holder/create", payload)
        body = response.json()
        self.assertEqual(body["code"], 200)
        policy = Policy.objects.get(policy_number=body["data"]["policy_number"])
        self.assertEqual(policy.status, "pending")
        self.assertEqual(policy.policy_holder.holder_name, "Alice")
        self.assertTrue(AuditLog.objects.filter(actor=self.user, action="CREATE_POLICY", target_id=policy.policy_number).exists())

    def test_cannot_create_policy_for_another_user(self):
        self.login("alice", "AlicePass!")
        payload = dict(user_id=self.other.id, insurance_id=self.product.id, holder_name="X", holder_id_card="X",
                       insured_name="X", insured_id_card="X", beneficiary_name="X", beneficiary_relationship="X",
                       holder_contact="1", holder_address="X", insured_health_status="X")
        response = self.client.post("/user/policy_holder/create", payload)
        self.assertEqual(response.status_code, 403)
        self.assertEqual(PolicyHolder.objects.filter(holder_name="X").count(), 0)

    # Payment ownership, state guard and privacy
    def test_payment_only_owner_and_only_pending(self):
        self.login("alice", "AlicePass!")
        forbidden = self.client.post("/user/payment/create", {"policy_number": self.policy_b.policy_number, "card_number": "4111111111111111", "cvv": "123"})
        self.assertEqual(forbidden.status_code, 403)
        self.policy_b.refresh_from_db()
        self.assertEqual(self.policy_b.status, "active")
        pending = Policy.objects.create(policy_number="POLPENDING1", user=self.user, insurance=self.product, policy_holder=self.holder_a,
                                        premium=Decimal("365.00"), status="pending")
        ok = self.client.post("/user/payment/create", {"policy_number": pending.policy_number, "card_number": "4111111111111111", "cvv": "123"})
        self.assertEqual(ok.json()["code"], 200)
        pending.refresh_from_db()
        self.assertEqual(pending.status, "active")
        self.assertEqual(self.client.post("/user/payment/create", {"policy_number": pending.policy_number}).json()["code"], 400)
        log = AuditLog.objects.get(action="PAY_POLICY", target_id="POLPENDING1")
        self.assertNotIn("4111111111111111", str(log.detail))
        self.assertNotIn("123", str(log.detail))

    # Claim state machine and audit trail
    def test_claim_review_workflow_rules_and_audit(self):
        claim = self.make_claim()
        self.login("alice", "AlicePass!")
        self.assertEqual(self.client.post(f"/user/claim/approve/{claim.id}/").status_code, 403)
        self.client.post("/user/logout")
        self.login("adjuster_test", "AdjustPass!")
        self.assertEqual(self.client.post(f"/user/claim/start-review/{claim.id}/").json()["code"], 200)
        claim.refresh_from_db()
        self.assertEqual(claim.status, "under_review")
        self.assertEqual(self.client.post(f"/user/claim/pay/{claim.id}/").json()["code"], 400)  # cannot skip approval
        self.assertEqual(self.client.post(f"/user/claim/approve/{claim.id}/", {"reviewer_notes": "材料齐全"}).json()["code"], 200)
        claim.refresh_from_db()
        self.assertEqual(claim.status, "approved")
        self.assertEqual(claim.reviewer_notes, "材料齐全")
        self.assertIsNotNone(claim.processed_at)
        self.assertEqual(self.client.post(f"/user/claim/approve/{claim.id}/").json()["code"], 400)  # no duplicate approval
        self.assertEqual(self.client.post(f"/user/claim/reject/{claim.id}/").json()["code"], 400)
        self.assertEqual(self.client.post(f"/user/claim/pay/{claim.id}/").json()["code"], 200)
        claim.refresh_from_db()
        self.assertEqual(claim.status, "paid")
        self.assertEqual(list(AuditLog.objects.filter(target_id=claim.claim_number).order_by("id").values_list("action", flat=True)),
                         ["START_CLAIM_REVIEW", "APPROVE_CLAIM", "PAY_CLAIM"])

    def test_cancelled_claim_cannot_be_approved(self):
        claim = self.make_claim("CLMTEST0002")
        self.login("alice", "AlicePass!")
        self.assertEqual(self.client.post(f"/user/cancel_claim/{claim.id}/").json()["code"], 200)
        claim.refresh_from_db()
        self.assertEqual(claim.status, "cancelled")
        self.assertIsNotNone(claim.processed_at)
        self.client.post("/user/logout")
        self.login("admin_test", "AdminPass!")
        self.assertEqual(self.client.post(f"/user/claim/approve/{claim.id}/").json()["code"], 400)
        claim.refresh_from_db()
        self.assertEqual(claim.status, "cancelled")

    def test_submit_claim_requires_active_own_policy(self):
        self.login("alice", "AlicePass!")
        base = dict(claimType="医疗理赔", amount="100.00", description="门诊治疗", accidentDate=str(timezone.localdate()), user_id=self.user.id)
        wrong_owner = self.client.post("/user/claim/create", dict(base, policyNumber=self.policy_b.policy_number))
        self.assertEqual(wrong_owner.json()["code"], 400)
        self.client.post("/user/logout")
        self.login("bob", "BobPass!")
        self.policy_b.status = "expired"
        self.policy_b.save(update_fields=["status"])
        inactive = self.client.post("/user/claim/create", dict(base, user_id=self.other.id, policyNumber=self.policy_b.policy_number))
        self.assertEqual(inactive.json()["code"], 400)
        self.assertEqual(Claim.objects.filter(user=self.other).count(), 0)

    def test_admin_can_inspect_audit_logs(self):
        self.login("admin_test", "AdminPass!")
        claim = self.make_claim("CLMTEST0003", status="submitted")
        self.client.post(f"/user/claim/reject/{claim.id}/", {"reason": "不在保障范围"})
        rows = self.client.get("/user/audit-logs/?action=REJECT_CLAIM").json()["data"]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["actor"], "admin_test")
        self.assertEqual(rows[0]["detail"]["to"], "rejected")
        self.assertNotIn("AdminPass!", str(rows))

    def test_default_policy_end_date_is_callable(self):
        field = Policy._meta.get_field("end_date")
        self.assertTrue(callable(field.default))
        self.assertEqual(field.get_default(), timezone.localdate() + timedelta(days=365))
