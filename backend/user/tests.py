"""Regression tests for the insurance claim system's core models and login API."""
from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.utils import timezone

from user.models import Claim, Insurance, Policy, PolicyHolder, SysUser


class InsuranceClaimTests(TestCase):
    def setUp(self):
        self.user = SysUser.objects.create(
            username="test_user", password="test-only", is_admin=False,
            phonenumber="13800000000", policyholder_name="测试用户",
        )
        self.product = Insurance.objects.create(
            name="测试医疗险", description="仅用于自动化测试", price=Decimal("365.00"),
            image_url="/static/test.jpg", category="医疗险", company="测试保险",
            duration=365, min_age=0, max_age=65,
        )
        self.holder = PolicyHolder.objects.create(
            user=self.user, insurance=self.product, holder_name="测试用户",
            holder_id_card="TEST-ID", insured_name="测试用户", insured_id_card="TEST-ID",
        )
        now = timezone.now()
        self.policy = Policy.objects.create(
            policy_number="POLTEST0001", user=self.user, insurance=self.product,
            policy_holder=self.holder, start_date=now.date(),
            end_date=now.date() + timedelta(days=365), premium=Decimal("365.00"), status="active",
        )

    def test_policy_has_unique_business_number(self):
        self.assertEqual(str(self.policy), "POLTEST0001 - test_user")
        self.assertEqual(self.policy.status, "active")

    def test_new_claim_defaults_to_submitted(self):
        claim = Claim.objects.create(
            claim_number="CLMTEST0001", policy=self.policy, user=self.user,
            claim_type="医疗理赔", incident_date=timezone.now().date(),
            incident_description="测试理赔申请", amount_claimed=Decimal("100.00"),
        )
        self.assertEqual(claim.status, "submitted")
        self.assertEqual(claim.documents, [])

    def test_login_returns_user_and_product_catalogue(self):
        response = self.client.post("/user/login?username=test_user&password=test-only")
        body = response.json()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(body["code"], 200)
        self.assertEqual(body["user"]["username"], "test_user")
        self.assertEqual(len(body["insurance"]), 1)
        self.assertEqual(body["insurance"][0]["name"], "测试医疗险")

    def test_policy_list_filters_by_user(self):
        response = self.client.get(f"/user/policy_list/{self.user.id}/")
        body = response.json()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(body["code"], 200)
        self.assertEqual(len(body["data"]), 1)
        self.assertEqual(body["data"][0]["policy_number"], "POLTEST0001")
