import decimal
import hmac
import json
import time
from datetime import timedelta, datetime
import random
import string

from django.core.files.storage import FileSystemStorage
from django.db import transaction
from django.contrib.auth.hashers import check_password
from django.http import HttpResponse, JsonResponse
from django.utils import timezone
from django.views import View
from user.models import SysUser, SysUserSerializer, Insurance, InsuranceSerializer, PolicyHolder, \
    PolicyHolderSerializer, Policy, Claim, AuditLog
from .verification_code import VerificationCodeGenerator
from .audit import log_action

import logging
# 配置日志
logging.basicConfig(level=logging.INFO)


class ProtectedView(View):
    """要求已登录；角色白名单为空表示任意已登录角色可访问。"""

    allowed_roles = ()

    def dispatch(self, request, *args, **kwargs):
        user = None
        user_id = request.session.get("user_id")
        if user_id:
            user = SysUser.objects.filter(id=user_id).first()
        if user is None:
            return JsonResponse({"code": 401, "info": "请先登录"}, status=401)
        if self.allowed_roles and user.role not in self.allowed_roles:
            return JsonResponse({"code": 403, "info": "当前角色无权执行此操作"}, status=403)
        request.app_user = user
        return super().dispatch(request, *args, **kwargs)

    def is_admin(self, request):
        return request.app_user.role == SysUser.ROLE_ADMIN

    def can_manage_claims(self, request):
        return request.app_user.role in (SysUser.ROLE_ADMIN, SysUser.ROLE_ADJUSTER)

    def can_access_user(self, request, user_id):
        return self.is_admin(request) or str(request.app_user.id) == str(user_id)


CAPTCHA_MAX_AGE_SECONDS = 300


class VerificationCodeView(View):
    def get(self, request):
        generator = VerificationCodeGenerator()
        image_stream = generator.get_verification_code(request)
        request.session["verification_code_created"] = int(time.time())
        return HttpResponse(image_stream.read(), content_type='image/jpeg')


class VerifyCodeView(View):
    def post(self, request):
        try:
            user_code = request.POST.get("verification_code").strip().lower()
        except AttributeError:
            return JsonResponse({'code': 400, 'info': '请输入验证码'})
        expected = (request.session.pop("verification_code", "") or "").lower()
        created = request.session.pop("verification_code_created", 0) or 0
        fresh = isinstance(created, int) and (int(time.time()) - created) <= CAPTCHA_MAX_AGE_SECONDS
        if expected and fresh and hmac.compare_digest(user_code, expected):
            return JsonResponse({'code': 200, 'info': '验证码正确'})
        return JsonResponse({'code': 400, 'info': '验证码错误或已过期'})


class LoginView(View):
    def post(self, request):
        username = (request.POST.get("username") or "").strip()
        password = request.POST.get("password") or ""
        try:
            user = SysUser.objects.get(username=username)
            if not check_password(password, user.password):
                return JsonResponse({'code': 500, 'info': '用户名或者密码错误！'})
            lists = Insurance.objects.all()
            serialized_insurances = [InsuranceSerializer(insurance).data for insurance in lists]
        except Exception as e:
            return JsonResponse({'code': 500, 'info': '用户名或者密码错误！'})
        request.session.cycle_key()
        request.session["user_id"] = user.id
        request.session["role"] = user.role
        user_data = SysUserSerializer(user).data
        user_data["is_admin"] = user.role == SysUser.ROLE_ADMIN
        log_action(request, "LOGIN", "user", user.id, {"role": user.role}, actor=user)
        return JsonResponse({'code': 200, 'insurance': serialized_insurances, 'user': user_data, 'info': '登录成功'})


class LogoutView(View):
    def post(self, request):
        user_id = request.session.get("user_id")
        if user_id:
            user = SysUser.objects.filter(id=user_id).first()
            if user:
                log_action(request, "LOGOUT", "user", user.id, actor=user)
        request.session.flush()
        return JsonResponse({'code': 200, 'info': '已退出登录'})


class PolicyHolderCreateView(ProtectedView):
    def post(self, request):
        try:
            # 兼容前端目前的 query-string 表单与标准 POST 表单。
            params = request.POST if request.POST else request.GET
            fields = ["user_id", "insurance_id", "holder_name", "holder_id_card", "insured_name",
                      "insured_id_card", "beneficiary_name", "beneficiary_relationship", "holder_contact",
                      "holder_address", "insured_health_status"]
            values = {name: (params.get(name) or "").strip() for name in fields}
            if any(value == "" for value in values.values()):
                return JsonResponse({'code': 400, 'info': '所有字段均为必填项，请检查后重试！'})
            if not self.can_access_user(request, values["user_id"]):
                return JsonResponse({'code': 403, 'info': '只能为本人办理投保'}, status=403)
            try:
                user_id = int(values["user_id"])
                insurance_id = int(values["insurance_id"])
                insurance = Insurance.objects.get(id=insurance_id, is_active=True)
            except (ValueError, Insurance.DoesNotExist):
                return JsonResponse({'code': 404, 'info': '未找到对应保险信息，请检查保险 ID！'})
            # 投保信息与保单必须同时成功或同时回滚。
            with transaction.atomic():
                policy_holder = PolicyHolder.objects.create(user_id=user_id, insurance=insurance, **{
                    key: values[key] for key in values if key not in ("user_id", "insurance_id")
                })
                start = timezone.localdate()
                policy = Policy.objects.create(
                    policy_number=f"POL{policy_holder.id}", user_id=user_id, insurance=insurance,
                    policy_holder=policy_holder, start_date=start,
                    end_date=start + timedelta(days=insurance.duration or 365),
                    premium=insurance.price, status='pending',
                )
                log_action(request, "CREATE_POLICY", "policy", policy.policy_number,
                           {"insurance_id": insurance.id, "status": "pending"})
            return JsonResponse({
                'code': 200,
                'info': '投保成功！',
                'data': {
                    'policy_number': policy.policy_number,
                    'premium': policy.premium,
                    'insurance_name': insurance.name
                }
            })
        except Exception as e:
            logger.exception("投保失败")
            return JsonResponse({'code': 500, 'info': '投保失败，请重试！'})


class PaymentCreateView(ProtectedView):
    def post(self, request):
        try:
            policy_number = (request.POST.get("policy_number") or "").strip()
            if not policy_number:
                return JsonResponse({'code': 400, 'info': '保单号不能为空'})
            # 支付为本地模拟；不保存或记录任何银行卡/CVV数据。
            with transaction.atomic():
                policy = Policy.objects.select_for_update().get(policy_number__iexact=policy_number)
                if not self.can_access_user(request, policy.user_id):
                    return JsonResponse({'code': 403, 'info': '无权支付他人保单'}, status=403)
                if policy.status != 'pending':
                    return JsonResponse({'code': 400, 'info': '只有待支付保单可以支付'})
                policy.status = 'active'
                policy.save(update_fields=['status'])
                log_action(request, "PAY_POLICY", "policy", policy.policy_number,
                           {"from": "pending", "to": "active", "channel": "local_mock"})
            return JsonResponse({'code': 200, 'info': '支付成功！'})
        except Policy.DoesNotExist:
            return JsonResponse({
                'code': 404,
                'info': '保单不存在，请检查保单号是否正确',
            })
        except Exception:
            logger.exception("支付状态更新失败")
            return JsonResponse({'code': 500, 'info': '支付失败，请重试！'})


class PaymentCancelView(ProtectedView):
    def delete(self, request, policy_number):
        try:
            with transaction.atomic():
                policy = Policy.objects.select_for_update().get(policy_number=policy_number)
                if not self.can_access_user(request, policy.user_id):
                    return JsonResponse({'code': 403, 'msg': '无权取消他人订单'}, status=403)
                if policy.status != 'pending':
                    return JsonResponse({'code': 400, 'msg': '只有待支付订单可以取消'})
                target_id = policy.policy_number
                policy.delete()
                log_action(request, "CANCEL_UNPAID_ORDER", "policy", target_id,
                           {"from": "pending", "to": "deleted"})
            return JsonResponse({'code': 200, 'msg': '订单删除成功', 'info': '订单取消成功'})
        except Policy.DoesNotExist:
            return JsonResponse({
                'code': 404,
                'msg': '保单不存在'
            })
        except Exception:
            logger.exception("取消未支付订单失败")
            return JsonResponse({
                'code': 500,
                'msg': '删除订单失败，请稍后重试'
            })


class ClaimCreateView(ProtectedView):
    def post(self, request):
        try:
            policy_number = (request.POST.get("policyNumber") or "").strip()
            claim_type = (request.POST.get("claimType") or "").strip()
            raw_amount = request.POST.get("amount")
            description = (request.POST.get("description") or "").strip()
            incident_date = request.POST.get("accidentDate")
            user_id = request.POST.get("user_id")
            if not all([policy_number, claim_type, raw_amount, description, incident_date, user_id]):
                return JsonResponse({'code': 400, 'info': '请完整填写理赔申请信息'})
            if not self.can_access_user(request, user_id):
                return JsonResponse({'code': 403, 'info': '只能为本人提交理赔申请'}, status=403)
            try:
                user_id_int = int(user_id)
                amount = decimal.Decimal(raw_amount)
                if not amount.is_finite() or amount <= 0:
                    raise decimal.InvalidOperation
                incident = datetime.strptime(incident_date, "%Y-%m-%d").date()
            except (ValueError, decimal.InvalidOperation):
                return JsonResponse({'code': 400, 'info': '索赔金额或事故日期格式错误'})
            try:
                policy = Policy.objects.get(policy_number=policy_number, user_id=user_id_int)
            except Policy.DoesNotExist:
                return JsonResponse({'code': 400, 'info': '保单号不存在，请检查！'})
            if policy.status != 'active':
                return JsonResponse({'code': 400, 'info': '只有生效中的保单可以申请理赔'})
            if incident > timezone.localdate():
                return JsonResponse({'code': 400, 'info': '事故日期不能晚于今天'})
            try:
                user = SysUser.objects.get(id=user_id_int)
            except SysUser.DoesNotExist:
                return JsonResponse({'code': 400, 'info': '申请人不存在，请检查！'})
            with transaction.atomic():
                now = datetime.now()
                claim_number = now.strftime("%Y%m%d%H%M%S") + ''.join(random.choices(string.ascii_letters + string.digits, k=6))
                claim = Claim.objects.create(
                    claim_number=claim_number, policy=policy, user=user, claim_type=claim_type,
                    amount_claimed=amount, incident_description=description, incident_date=incident, status='submitted',
                )
                fs = FileSystemStorage()
                file_paths = []
                for upload in request.FILES.getlist('files'):
                    if upload.size > 5 * 1024 * 1024:
                        continue
                    if upload.content_type not in ['image/jpeg', 'image/png', 'application/pdf']:
                        continue
                    filename = fs.save(f'claims/{claim_number}/{upload.name}', upload)
                    file_paths.append(fs.url(filename))
                claim.documents = file_paths
                claim.save(update_fields=['documents'])
                log_action(request, "SUBMIT_CLAIM", "claim", claim.claim_number,
                           {"policy_number": policy.policy_number, "amount": str(amount), "attachments": len(file_paths)})
            return JsonResponse({
                'code': 200,
                'info': '理赔申请已提交！',
                'data': {
                    'claim_id': claim.id
                }
            })
        except Exception:
            logger.exception("理赔申请提交失败")
            return JsonResponse({'code': 500, 'info': '理赔申请失败，请重试！'})


class ClaimUploadView(ProtectedView):
    def post(self, request):
        try:
            files = request.FILES.getlist('files')
            saved_files = []

            for file in files:
                # 验证文件类型和大小
                if file.size > 5 * 1024 * 1024:  # 5MB限制
                    continue

                if not file.content_type in ['image/jpeg', 'image/png', 'application/pdf']:
                    continue

                # 保存文件
                fs = FileSystemStorage()
                filename = fs.save(f'claims/{request.app_user.id}/{file.name}', file)
                saved_files.append({
                    'name': file.name,
                    'url': fs.url(filename),
                    'size': file.size
                })

            return JsonResponse({
                'code': 200,
                'data': saved_files
            })
        except Exception:
            logger.exception("理赔材料上传失败")
            return JsonResponse({
                'code': 500,
                'info': '文件上传失败，请稍后重试'
            })


class PolicyRenewView(ProtectedView):
    def post(self, request, policy_id):
        try:
            with transaction.atomic():
                policy = Policy.objects.select_for_update().select_related('insurance').get(id=policy_id)
                if not self.can_access_user(request, policy.user_id):
                    return JsonResponse({'code': 403, 'msg': '无权为他人保单续保'}, status=403)
                if policy.status != 'active':
                    return JsonResponse({'code': 400, 'msg': '只有生效中的保单可以续保'})
                old_end = policy.end_date.isoformat()
                policy.end_date = policy.end_date + timedelta(days=policy.insurance.duration or 365)
                policy.renewal_count += 1
                policy.save(update_fields=['end_date', 'renewal_count'])
                log_action(request, "RENEW_POLICY", "policy", policy.policy_number,
                           {"old_end_date": old_end, "new_end_date": policy.end_date.isoformat(), "renewal_count": policy.renewal_count})
            return JsonResponse({
                'code': 200,
                'msg': '续保成功'
            })
        except Policy.DoesNotExist:
            return JsonResponse({
                'code': 404,
                'msg': '保单不存在'
            })
        except Exception:
            logger.exception("保单续保失败")
            return JsonResponse({
                'code': 500,
                'msg': '续保失败，请稍后重试'
            })


class UserPolicyListView(ProtectedView):
    def get(self, request, user_id):
        try:
            user = SysUser.objects.get(id=user_id)
            if not self.can_access_user(request, user_id) and not self.can_manage_claims(request):
                return JsonResponse({'code': 403, 'msg': '无权查看他人保单'}, status=403)
            if self.can_manage_claims(request):
                policies = Policy.objects.select_related(
                    'insurance', 'policy_holder'
                )
            else:
                policies = Policy.objects.filter(user_id=user_id).select_related(
                    'insurance', 'policy_holder'
                )

            policy_list = []
            for policy in policies:
                policy_list.append({
                    'id': policy.id,
                    'policy_number': policy.policy_number,
                    'insurance_id': policy.insurance.id,
                    'insurance_name': policy.insurance.name,
                    'holder_name': policy.policy_holder.holder_name,
                    'holder_contact': policy.policy_holder.holder_contact,
                    'holder_address': policy.policy_holder.holder_address,
                    'insured_health_status': policy.policy_holder.insured_health_status,
                    'insured_name': policy.policy_holder.insured_name,
                    'beneficiary_name': policy.policy_holder.beneficiary_name,
                    'beneficiary_relationship': policy.policy_holder.beneficiary_relationship,
                    'start_date': policy.start_date.strftime('%Y-%m-%d'),
                    'end_date': policy.end_date.strftime('%Y-%m-%d'),
                    'premium': float(policy.premium),
                    'status': policy.status
                })

            return JsonResponse({
                'code': 200,
                'data': policy_list
            })
        except SysUser.DoesNotExist:
            return JsonResponse({
                'code': 404,
                'msg': '用户不存在'
            })
        except Exception as e:
            return JsonResponse({
                'code': 500,
                'msg': f'获取保单列表失败: {str(e)}'
            })


class ClaimListView(ProtectedView):
    def get(self, request, user_id):
        try:
            if not self.can_access_user(request, user_id):
                return JsonResponse({'code': 403, 'msg': '无权查看他人理赔记录'}, status=403)
            claims = Claim.objects.filter(user_id=user_id).select_related('policy', 'user')

            claim_list = []
            for claim in claims:
                claim_list.append({
                    'id': claim.id,
                    'claim_number': claim.claim_number,
                    'policy_id': claim.policy.id,
                    'policy_number': claim.policy.policy_number,
                    'user_id': claim.user.id,
                    'user_name': claim.user.username,
                    'claim_type': claim.claim_type,
                    'incident_date': claim.incident_date.strftime('%Y-%m-%d'),
                    'incident_description': claim.incident_description,
                    'amount_claimed': float(claim.amount_claimed),
                    'status': claim.status,
                    'documents': claim.documents,
                    'submitted_at': claim.submitted_at.strftime('%Y-%m-%d %H:%M:%S'),
                    'processed_at': claim.processed_at.strftime('%Y-%m-%d %H:%M:%S') if claim.processed_at else None,
                    'reviewer_notes': claim.reviewer_notes
                })

            return JsonResponse({
                'code': 200,
                'data': claim_list
            })
        except Exception as e:
            return JsonResponse({
                'code': 500,
                'msg': f'获取理赔列表失败: {str(e)}'
            })


class CancelPolicyView(ProtectedView):
    def post(self, request, policy_id):
        try:
            with transaction.atomic():
                policy = Policy.objects.select_for_update().get(id=policy_id)
                if not self.can_access_user(request, policy.user_id):
                    return JsonResponse({'code': 403, 'msg': '无权为他人保单退保'}, status=403)
                if policy.status != 'active':
                    return JsonResponse({'code': 400, 'msg': '只有生效中的保单可以退保'})
                policy.status = 'cancelled'
                policy.save(update_fields=['status'])
                log_action(request, "CANCEL_POLICY", "policy", policy.policy_number,
                           {"from": "active", "to": "cancelled"})
            return JsonResponse({
                'code': 200,
                'msg': '退保成功'
            })
        except Policy.DoesNotExist:
            return JsonResponse({
                'code': 404,
                'msg': '保单不存在'
            })
        except Exception:
            logger.exception("保单退保失败")
            return JsonResponse({
                'code': 500,
                'msg': '退保失败，请稍后重试'
            })


class CancelClaimView(ProtectedView):
    def post(self, request, claim_id):
        try:
            with transaction.atomic():
                claim = Claim.objects.select_for_update().get(id=claim_id)
                if not self.can_access_user(request, claim.user_id) and not self.is_admin(request):
                    return JsonResponse({'code': 403, 'msg': '无权取消他人理赔申请'}, status=403)
                if claim.status != 'submitted':
                    return JsonResponse({'code': 400, 'msg': '只有已提交的理赔申请可以取消'})
                claim.status = 'cancelled'
                claim.processed_at = timezone.now()
                claim.save(update_fields=['status', 'processed_at'])
                log_action(request, "CANCEL_CLAIM", "claim", claim.claim_number,
                           {"from": "submitted", "to": "cancelled"})
            return JsonResponse({
                'code': 200,
                'msg': '取消理赔成功'
            })
        except Claim.DoesNotExist:
            return JsonResponse({
                'code': 404,
                'msg': '理赔申请不存在'
            })
        except Exception:
            logger.exception("取消理赔失败")
            return JsonResponse({
                'code': 500,
                'msg': '取消理赔失败，请稍后重试'
            })


class UserSearchView(ProtectedView):
    allowed_roles = (SysUser.ROLE_ADMIN,)
    def get(self, request):
        try:
            query = request.GET.get('query', '')
            if query:
                users = SysUser.objects.filter(username__icontains=query, role=SysUser.ROLE_POLICYHOLDER)
            else:
                users = SysUser.objects.filter(role=SysUser.ROLE_POLICYHOLDER)

            user_list = []
            for user in users:
                user_list.append({
                    'id': user.id,
                    'username': user.username,
                    'phonenumber': user.phonenumber,
                    'policyholder_name': user.policyholder_name,
                    'policyholder_id_number': user.policyholder_id_number,
                    'policyholder_email': user.policyholder_email,
                })

            return JsonResponse({
                'code': 200,
                'data': user_list
            })
        except Exception as e:
            return JsonResponse({
                'code': 500,
                'msg': f'搜索用户失败: {str(e)}'
            })


class UserDeleteView(ProtectedView):
    allowed_roles = (SysUser.ROLE_ADMIN,)
    def delete(self, request, user_id):
        try:
            user = SysUser.objects.get(id=user_id)
            if user.id == request.app_user.id:
                return JsonResponse({'code': 400, 'msg': '不能删除当前登录账号'})
            with transaction.atomic():
                target_name = user.username
                Claim.objects.filter(user=user).delete()
                Policy.objects.filter(user=user).delete()
                PolicyHolder.objects.filter(user=user).delete()
                user.delete()
                log_action(request, "DELETE_USER", "user", user_id, {"username": target_name})
            return JsonResponse({
                'code': 200,
                'msg': '用户删除成功'
            })
        except SysUser.DoesNotExist:
            return JsonResponse({
                'code': 404,
                'msg': '用户不存在'
            })
        except Exception as e:
            return JsonResponse({
                'code': 500,
                'msg': f'删除用户失败: {str(e)}'
            })


class PolicySearchView(ProtectedView):
    allowed_roles = (SysUser.ROLE_ADMIN,)
    def get(self, request):
        try:
            query = request.GET.get('query', '')
            if query:
                policies = Policy.objects.select_related('user', 'insurance', 'policy_holder').filter(policy_number__icontains=query)
            else:
                policies = Policy.objects.select_related('user', 'insurance', 'policy_holder')

            policy_list = []
            for policy in policies:
                policy_list.append({
                    'id': policy.id,
                    'policy_number': policy.policy_number,
                    'user': {
                        'id': policy.user.id,
                        'username': policy.user.username
                    },
                    'insurance': {
                        'id': policy.insurance.id,
                        'name': policy.insurance.name
                    },
                    'policy_holder': {
                        'id': policy.policy_holder.id,
                        'name': policy.policy_holder.holder_name
                    },
                    'start_date': str(policy.start_date),
                    'end_date': str(policy.end_date),
                    'premium': str(policy.premium),
                    'status': policy.status,
                    'created_at': str(policy.created_at),
                    'renewal_count': policy.renewal_count,
                    'auto_renewal': policy.auto_renewal
                })

            return JsonResponse({
                'code': 200,
                'data': policy_list
            })
        except Exception as e:
            return JsonResponse({
                'code': 500,
                'msg': f'搜索保单失败: {str(e)}'
            })


class PolicyDeleteView(ProtectedView):
    allowed_roles = (SysUser.ROLE_ADMIN,)
    def delete(self, request, policy_id):
        try:
            with transaction.atomic():
                policy = Policy.objects.get(id=policy_id)
                target_id = policy.policy_number
                policy.delete()
                log_action(request, "DELETE_POLICY", "policy", target_id)
            return JsonResponse({
                'code': 200,
                'msg': '保单删除成功'
            })
        except Policy.DoesNotExist:
            return JsonResponse({
                'code': 404,
                'msg': '保单不存在'
            })
        except Exception as e:
            return JsonResponse({
                'code': 500,
                'msg': f'删除保单失败: {str(e)}'
            })


class ClaimSearchView(ProtectedView):
    allowed_roles = (SysUser.ROLE_ADMIN, SysUser.ROLE_ADJUSTER)
    def get(self, request):
        try:
            query = request.GET.get('query', '')
            status = request.GET.get('status', '')

            claims = Claim.objects.select_related('policy', 'user').all()

            if query:
                claims = claims.filter(claim_number__icontains=query)

            if status:
                claims = claims.filter(status=status)

            claim_list = []
            for claim in claims:
                claim_list.append({
                    'id': claim.id,
                    'claim_number': claim.claim_number,
                    'policy_number': claim.policy.policy_number,
                    'user_name': claim.user.username,
                    'claim_type': claim.claim_type,
                    'incident_date': str(claim.incident_date),
                    'incident_description': claim.incident_description,
                    'amount_claimed': float(claim.amount_claimed),
                    'status': claim.status,
                    'submitted_at': str(claim.submitted_at),
                    'processed_at': str(claim.processed_at) if claim.processed_at else None,
                    'reviewer_notes': claim.reviewer_notes,
                    'documents': claim.documents
                })

            return JsonResponse({
                'code': 200,
                'data': claim_list
            })
        except Exception as e:
            return JsonResponse({
                'code': 500,
                'msg': f'获取理赔申请列表失败: {str(e)}'
            })


class ClaimApproveView(ProtectedView):
    allowed_roles = (SysUser.ROLE_ADMIN, SysUser.ROLE_ADJUSTER)
    def post(self, request, claim_id):
        try:
            with transaction.atomic():
                claim = Claim.objects.select_for_update().get(id=claim_id)
                if claim.status not in ('submitted', 'under_review'):
                    return JsonResponse({'code': 400, 'msg': '当前理赔状态不允许审核通过'})
                previous = claim.status
                claim.status = 'approved'
                claim.processed_at = timezone.now()
                note = (request.POST.get('reviewer_notes') or request.POST.get('reason') or '').strip()
                if note:
                    claim.reviewer_notes = note[:2000]
                claim.save(update_fields=['status', 'processed_at', 'reviewer_notes'])
                log_action(request, "APPROVE_CLAIM", "claim", claim.claim_number,
                           {"from": previous, "to": "approved", "note": note[:200]})
            return JsonResponse({
                'code': 200,
                'msg': '理赔申请通过成功'
            })
        except Claim.DoesNotExist:
            return JsonResponse({
                'code': 404,
                'msg': '理赔申请不存在'
            })
        except Exception:
            logger.exception("理赔审核通过失败")
            return JsonResponse({
                'code': 500,
                'msg': '通过理赔申请失败，请稍后重试'
            })


class ClaimRejectView(ProtectedView):
    allowed_roles = (SysUser.ROLE_ADMIN, SysUser.ROLE_ADJUSTER)
    def post(self, request, claim_id):
        try:
            with transaction.atomic():
                claim = Claim.objects.select_for_update().get(id=claim_id)
                if claim.status not in ('submitted', 'under_review'):
                    return JsonResponse({'code': 400, 'msg': '当前理赔状态不允许审核拒绝'})
                previous = claim.status
                claim.status = 'rejected'
                claim.processed_at = timezone.now()
                note = (request.POST.get('reviewer_notes') or request.POST.get('reason') or '').strip()
                if note:
                    claim.reviewer_notes = note[:2000]
                claim.save(update_fields=['status', 'processed_at', 'reviewer_notes'])
                log_action(request, "REJECT_CLAIM", "claim", claim.claim_number,
                           {"from": previous, "to": "rejected", "note": note[:200]})
            return JsonResponse({
                'code': 200,
                'msg': '理赔申请拒绝成功'
            })
        except Claim.DoesNotExist:
            return JsonResponse({
                'code': 404,
                'msg': '理赔申请不存在'
            })
        except Exception:
            logger.exception("理赔审核拒绝失败")
            return JsonResponse({
                'code': 500,
                'msg': '拒绝理赔申请失败，请稍后重试'
            })


class ClaimStartReviewView(ProtectedView):
    allowed_roles = (SysUser.ROLE_ADMIN, SysUser.ROLE_ADJUSTER)

    def post(self, request, claim_id):
        try:
            with transaction.atomic():
                claim = Claim.objects.select_for_update().get(id=claim_id)
                if claim.status != 'submitted':
                    return JsonResponse({'code': 400, 'msg': '只有已提交的理赔申请可以开始审核'})
                claim.status = 'under_review'
                claim.save(update_fields=['status'])
                log_action(request, "START_CLAIM_REVIEW", "claim", claim.claim_number,
                           {"from": "submitted", "to": "under_review"})
            return JsonResponse({'code': 200, 'msg': '已开始审核'})
        except Claim.DoesNotExist:
            return JsonResponse({'code': 404, 'msg': '理赔申请不存在'})
        except Exception:
            logger.exception("开始审核失败")
            return JsonResponse({'code': 500, 'msg': '操作失败，请稍后重试'})


class ClaimPayView(ProtectedView):
    allowed_roles = (SysUser.ROLE_ADMIN, SysUser.ROLE_ADJUSTER)

    def post(self, request, claim_id):
        try:
            with transaction.atomic():
                claim = Claim.objects.select_for_update().get(id=claim_id)
                if claim.status != 'approved':
                    return JsonResponse({'code': 400, 'msg': '只有审核通过的理赔案件可以标记已赔付'})
                claim.status = 'paid'
                claim.save(update_fields=['status'])
                log_action(request, "PAY_CLAIM", "claim", claim.claim_number,
                           {"from": "approved", "to": "paid", "amount": str(claim.amount_claimed)})
            return JsonResponse({'code': 200, 'msg': '已标记为已赔付'})
        except Claim.DoesNotExist:
            return JsonResponse({'code': 404, 'msg': '理赔申请不存在'})
        except Exception:
            logger.exception("理赔结案失败")
            return JsonResponse({'code': 500, 'msg': '操作失败，请稍后重试'})


class AuditLogListView(ProtectedView):
    allowed_roles = (SysUser.ROLE_ADMIN,)

    def get(self, request):
        try:
            logs = AuditLog.objects.select_related('actor').all()
            action = (request.GET.get('action') or '').strip()
            target_type = (request.GET.get('target_type') or '').strip()
            if action:
                logs = logs.filter(action=action)
            if target_type:
                logs = logs.filter(target_type=target_type)
            rows = []
            for item in logs[:200]:
                rows.append({
                    'id': item.id, 'actor': item.actor_name, 'actor_role': item.actor_role,
                    'action': item.action, 'target_type': item.target_type, 'target_id': item.target_id,
                    'detail': item.detail, 'ip_address': item.ip_address,
                    'created_at': item.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                })
            return JsonResponse({'code': 200, 'data': rows})
        except Exception:
            logger.exception("读取操作日志失败")
            return JsonResponse({'code': 500, 'msg': '读取操作日志失败'})


class PolicyUpdateView(ProtectedView):
    def post(self, request, policy_id):
        try:
            with transaction.atomic():
                policy = Policy.objects.select_for_update().select_related('policy_holder').get(id=policy_id)
                if not self.can_access_user(request, policy.user_id):
                    return JsonResponse({'code': 403, 'msg': '无权修改他人保单'}, status=403)
                if policy.status != 'pending':
                    return JsonResponse({'code': 400, 'msg': '只有待生效的保单可以修改'})
                holder = policy.policy_holder
                fields = ["insured_name", "beneficiary_name", "holder_contact", "holder_address",
                          "insured_health_status", "beneficiary_relationship"]
                updates = {}
                for field in fields:
                    value = request.POST.get(field)
                    if value is not None:
                        setattr(holder, field, value.strip())
                        updates[field] = value.strip()
                holder.save()
                log_action(request, "UPDATE_POLICY", "policy", policy.policy_number, {"updated_fields": list(updates)})
            return JsonResponse({
                'code': 200,
                'msg': '保单信息修改成功'
            })

        except Policy.DoesNotExist:
            return JsonResponse({
                'code': 404,
                'msg': '保单不存在'
            })
        except Exception:
            logger.exception("修改保单信息失败")
            return JsonResponse({
                'code': 500,
                'msg': '修改保单信息失败，请稍后重试'
            })
