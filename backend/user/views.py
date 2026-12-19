import decimal
from datetime import timedelta, datetime
import random
import string

from django.core.files.storage import FileSystemStorage
from django.http import HttpResponse, JsonResponse
from django.utils import timezone
from django.views import View
from user.models import SysUser, SysUserSerializer, Insurance, InsuranceSerializer, PolicyHolder, \
    PolicyHolderSerializer, Policy, Claim
from .verification_code import VerificationCodeGenerator

import logging
# 配置日志
logging.basicConfig(level=logging.INFO)


class VerificationCodeStorage:
    code = None


class VerificationCodeView(View):
    def get(self, request):
        generator = VerificationCodeGenerator()
        image_stream = generator.get_verification_code(request)
        VerificationCodeStorage.code = request.session.get('verification_code', '').lower()
        print(VerificationCodeStorage.code)
        return HttpResponse(image_stream.read(), content_type='image/jpeg')


class VerifyCodeView(View):
    def post(self, request):
        try:
            user_code = request.POST.get("verification_code").strip().lower()
            if user_code == VerificationCodeStorage.code:
                return JsonResponse({'code': 200, 'info': '验证码正确'})
            return JsonResponse({'code': 400, 'info': '验证码错误'})
        except Exception as e:
            return JsonResponse({'code': 500, 'info': '服务器内部错误'})


class LoginView(View):
    def post(self, request):
        username = request.GET.get("username")
        password = request.GET.get("password")
        try:
            # 获取用户个人数据
            user = SysUser.objects.get(username=username, password=password)
            # 获取所有保险数据
            lists = Insurance.objects.all()
            serialized_insurances = [InsuranceSerializer(insurance).data for insurance in lists]
        except Exception as e:
            return JsonResponse({'code': 500, 'info': '用户名或者密码错误！'})
        return JsonResponse({'code': 200, 'insurance': serialized_insurances, 'user': SysUserSerializer(user).data, 'info': '登录成功'})


class PolicyHolderCreateView(View):
    def post(self, request):
        try:
            # 获取请求参数
            user_id = request.GET.get("user_id")
            insurance_id = request.GET.get("insurance_id")
            holder_name = request.GET.get("holder_name")
            holder_id_card = request.GET.get("holder_id_card")
            insured_name = request.GET.get("insured_name")
            insured_id_card = request.GET.get("insured_id_card")
            beneficiary_name = request.GET.get("beneficiary_name")
            beneficiary_relationship = request.GET.get("beneficiary_relationship")
            holder_contact = request.GET.get("holder_contact")
            holder_address = request.GET.get("holder_address")
            insured_health_status = request.GET.get("insured_health_status")
            verification_code = request.GET.get("verification_code")
            # 数据验证
            required_fields = [
                user_id, insurance_id, holder_name, holder_id_card,
                insured_name, insured_id_card, beneficiary_name,
                beneficiary_relationship, holder_contact, holder_address,
                insured_health_status, verification_code
            ]
            if any(field is None or field.strip() == '' for field in required_fields):
                return JsonResponse({'code': 400, 'info': '所有字段均为必填项，请检查后重试！'})

            # 创建投保记录
            policy_holder = PolicyHolder.objects.create(
                user_id=user_id,
                insurance_id=insurance_id,
                holder_name=holder_name,
                holder_id_card=holder_id_card,
                insured_name=insured_name,
                insured_id_card=insured_id_card,
                beneficiary_name=beneficiary_name,
                beneficiary_relationship=beneficiary_relationship,
                holder_contact=holder_contact,
                holder_address=holder_address,
                insured_health_status=insured_health_status
            )

            # 通过 insurance_id 查询保险信息
            try:
                insurance = Insurance.objects.get(id=insurance_id)
                insurance_name = insurance.name
                premium = insurance.price
            except Insurance.DoesNotExist:
                return JsonResponse({'code': 404, 'info': '未找到对应保险信息，请检查保险 ID！'})

            # 创建保单记录
            policy = Policy.objects.create(
                policy_number=f"POL{policy_holder.id}",  # 生成保单号
                user_id=user_id,
                insurance_id=insurance_id,
                policy_holder_id=policy_holder.id,
                start_date=timezone.now().date(),  # 保单生效日期
                end_date=timezone.now().date() + timedelta(days=365),  # 保单失效日期
                premium=premium,
                status='pending'  # 初始状态为 pending
            )

            # 返回成功响应
            return JsonResponse({
                'code': 200,
                'info': '投保成功！',
                'data': {
                    'policy_number': policy.policy_number,
                    'premium': policy.premium,
                    'insurance_name': insurance_name
                }
            })
        except Exception as e:
            print(f"系统错误: {e}")
            return JsonResponse({'code': 500, 'info': '投保失败，请重试！'})


class PaymentCreateView(View):
    def post(self, request):
        try:
            # 获取请求参数 - 使用 POST 而不是 GET
            policy_number = request.POST.get("policy_number").strip()  # 去除前后空格
            card_number = request.POST.get("card_number")
            expiry_date = request.POST.get("expiry_date")
            cvv = request.POST.get("cvv")

            # 查找保单
            policy = Policy.objects.get(policy_number__iexact=policy_number)

            # 更新保单状态
            policy.status = 'active'
            policy.save()

            return JsonResponse({'code': 200, 'info': '支付成功！'})

        except Policy.DoesNotExist:
            # 更详细的错误信息
            return JsonResponse({
                'code': 404,
                'info': f'保单不存在！查询的保单号: {policy_number}',
                'suggestions': '请检查保单号是否正确或联系客服'
            })
        except Exception as e:
            print(f"Payment error: {str(e)}")
            return JsonResponse({
                'code': 500,
                'info': '支付失败，请重试！',
                'debug': str(e)  # 仅开发环境显示
            })


class PaymentCancelView(View):
    def delete(self, request, policy_number):
        try:
            print("policy_number:" + policy_number)
            policy = Policy.objects.get(policy_number=policy_number)
            policy.delete()
            # policy_holder = PolicyHolder.objects.get(id=)
            return JsonResponse({
                'code': 200,
                'msg': '订单删除成功'
            })
        except Policy.DoesNotExist:
            return JsonResponse({
                'code': 404,
                'msg': '保单不存在'
            })
        except Exception as e:
            return JsonResponse({
                'code': 500,
                'msg': f'删除订单失败: {str(e)}'
            })


class ClaimCreateView(View):
    def post(self, request):
        try:
            # 获取请求参数
            policyNumber = request.POST.get("policyNumber")
            claimType = request.POST.get("claimType")
            amount = request.POST.get("amount")
            description = request.POST.get("description")
            incident_date = request.POST.get("accidentDate")
            user_id = request.POST.get("user_id")

            # 验证保单号是否存在
            try:
                policy = Policy.objects.get(policy_number=policyNumber, user_id=user_id)
            except Policy.DoesNotExist:
                return JsonResponse({'code': 400, 'info': '保单号不存在，请检查！'})

            # 验证索赔金额是否合法
            try:
                amount = decimal.Decimal(amount)
            except decimal.InvalidOperation:
                return JsonResponse({'code': 400, 'info': '索赔金额格式错误，请输入有效的数字！'})

            # 验证申请人是否存在
            try:
                user = SysUser.objects.get(id=user_id)
            except SysUser.DoesNotExist:
                return JsonResponse({'code': 400, 'info': '申请人不存在，请检查！'})

            # 生成唯一的理赔编号
            now = datetime.now()
            timestamp = now.strftime("%Y%m%d%H%M%S")
            random_str = ''.join(random.choices(string.ascii_letters + string.digits, k=6))
            claim_number = f"{timestamp}{random_str}"

            # 创建理赔记录
            claim = Claim.objects.create(
                claim_number=claim_number,
                policy=policy,
                user=user,
                claim_type=claimType,
                amount_claimed=amount,
                incident_description=description,
                incident_date=incident_date,
                status='submitted',
            )

            # 获取上传的文件
            files = request.FILES.getlist('files')
            fs = FileSystemStorage()
            file_paths = []
            for file in files:
                # 验证文件类型和大小
                if file.size > 5 * 1024 * 1024:  # 5MB限制
                    continue
                if not file.content_type in ['image/jpeg', 'image/png', 'application/pdf']:
                    continue
                filename = fs.save(f'claims/{file.name}', file)
                file_paths.append(fs.url(filename))

            # 将文件路径列表保存到 documents 字段
            claim.documents = file_paths
            claim.save()

            # 返回成功响应
            return JsonResponse({
                'code': 200,
                'info': '理赔申请已提交！',
                'data': {
                    'claim_id': claim.id
                }
            })
        except Exception as e:
            return JsonResponse({'code': 500, 'info': '理赔申请失败，请重试！'})


class ClaimUploadView(View):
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
                filename = fs.save(f'claims/{file.name}', file)
                saved_files.append({
                    'name': file.name,
                    'url': fs.url(filename),
                    'size': file.size
                })

            return JsonResponse({
                'code': 200,
                'data': saved_files
            })
        except Exception as e:
            return JsonResponse({
                'code': 500,
                'info': str(e)
            })


class PolicyRenewView(View):
    def post(self, request, policy_id):
        try:
            policy = Policy.objects.get(id=policy_id)
            if policy.status != 'active':
                return JsonResponse({
                    'code': 400,
                    'msg': '只有生效中的保单可以续保'
                })

            # 续保
            insurance = policy.insurance
            duration = insurance.duration
            new_end_date = policy.end_date + timedelta(days=duration)

            policy.end_date = new_end_date
            policy.renewal_count += 1
            policy.save()

            return JsonResponse({
                'code': 200,
                'msg': '续保成功'
            })
        except Policy.DoesNotExist:
            return JsonResponse({
                'code': 404,
                'msg': '保单不存在'
            })
        except Exception as e:
            return JsonResponse({
                'code': 500,
                'msg': f'续保失败: {str(e)}'
            })


class UserPolicyListView(View):
    def get(self, request, user_id):
        try:
            # 检查用户是否为管理员
            user = SysUser.objects.get(id=user_id)
            if user.is_admin:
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


class ClaimListView(View):
    def get(self, request, user_id):
        try:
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


class CancelPolicyView(View):
    def post(self, request, policy_id):
        try:
            policy = Policy.objects.get(id=policy_id)
            if policy.status != 'active':
                return JsonResponse({
                    'code': 400,
                    'msg': '只有生效中的保单可以退保'
                })

            policy.status = 'cancelled'
            policy.save()

            return JsonResponse({
                'code': 200,
                'msg': '退保成功'
            })
        except Policy.DoesNotExist:
            return JsonResponse({
                'code': 404,
                'msg': '保单不存在'
            })
        except Exception as e:
            return JsonResponse({
                'code': 500,
                'msg': f'退保失败: {str(e)}'
            })


class CancelClaimView(View):
    def post(self, request, claim_id):
        try:
            claim = Claim.objects.get(id=claim_id)
            if claim.status != 'submitted':
                return JsonResponse({
                    'code': 400,
                    'msg': '只有已提交的理赔申请可以取消'
                })

            claim.status = 'cancelled'
            claim.save()

            return JsonResponse({
                'code': 200,
                'msg': '取消理赔成功'
            })
        except Claim.DoesNotExist:
            return JsonResponse({
                'code': 404,
                'msg': '理赔申请不存在'
            })
        except Exception as e:
            return JsonResponse({
                'code': 500,
                'msg': f'取消理赔失败: {str(e)}'
            })


class UserSearchView(View):
    def get(self, request):
        try:
            query = request.GET.get('query', '')
            if query:
                users = SysUser.objects.filter(username__icontains=query, is_admin=False)
            else:
                users = SysUser.objects.filter(is_admin=False)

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


class UserDeleteView(View):
    def delete(self, request, user_id):
        try:
            user = SysUser.objects.get(id=user_id)
            # 同步删除关联表中的数据
            Claim.objects.filter(user=user).delete()
            Policy.objects.filter(user=user).delete()
            PolicyHolder.objects.filter(user=user).delete()
            user.delete()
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


class PolicySearchView(View):
    def get(self, request):
        try:
            query = request.GET.get('query', '')
            if query:
                policies = Policy.objects.filter(policy_number__icontains=query)
            else:
                policies = Policy.objects.all()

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
                        'name': policy.policy_holder.name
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


class PolicyDeleteView(View):
    def delete(self, request, policy_id):
        try:
            policy = Policy.objects.get(id=policy_id)
            policy.delete()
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


class ClaimSearchView(View):
    def get(self, request):
        try:
            query = request.GET.get('query', '')
            status = request.GET.get('status', '')

            claims = Claim.objects.all()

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


class ClaimApproveView(View):
    def post(self, request, claim_id):
        try:
            claim = Claim.objects.get(id=claim_id)
            claim.status = 'approved'
            claim.processed_at = timezone.now()
            claim.save()
            return JsonResponse({
                'code': 200,
                'msg': '理赔申请通过成功'
            })
        except Claim.DoesNotExist:
            return JsonResponse({
                'code': 404,
                'msg': '理赔申请不存在'
            })
        except Exception as e:
            return JsonResponse({
                'code': 500,
                'msg': f'通过理赔申请失败: {str(e)}'
            })


class ClaimRejectView(View):
    def post(self, request, claim_id):
        try:
            claim = Claim.objects.get(id=claim_id)
            claim.status = 'rejected'
            claim.processed_at = timezone.now()
            claim.save()
            return JsonResponse({
                'code': 200,
                'msg': '理赔申请拒绝成功'
            })
        except Claim.DoesNotExist:
            return JsonResponse({
                'code': 404,
                'msg': '理赔申请不存在'
            })
        except Exception as e:
            return JsonResponse({
                'code': 500,
                'msg': f'拒绝理赔申请失败: {str(e)}'
            })


class PolicyUpdateView(View):
    def post(self, request, policy_id):
        try:
            # 获取要修改的保单对象
            policy = Policy.objects.get(id=policy_id)

            # 检查是否只有待生效的保单可以修改
            if policy.status != 'pending':
                return JsonResponse({
                    'code': 400,
                    'msg': '只有待生效的保单可以修改'
                })

            # 更新保单信息
            policy.policy_holder.insured_name = request.POST.get("insured_name")
            policy.policy_holder.beneficiary_name = request.POST.get("beneficiary_name")
            policy.policy_holder.holder_contact = request.POST.get("holder_contact")
            policy.policy_holder.holder_address = request.POST.get("holder_address")
            policy.policy_holder.insured_health_status = request.POST.get("insured_health_status")
            policy.policy_holder.beneficiary_relationship = request.POST.get("beneficiary_relationship")

            print(f"Insured Name: {policy.policy_holder.insured_name}")
            print(f"Beneficiary Name: {policy.policy_holder.beneficiary_name}")
            print(f"Holder Contact: {policy.policy_holder.holder_contact}")
            print(f"Holder Address: {policy.policy_holder.holder_address}")
            print(f"Insured Health Status: {policy.policy_holder.insured_health_status}")
            print(f"Beneficiary Relationship: {policy.policy_holder.beneficiary_relationship}")

            # 保存修改后的保单信息
            policy.policy_holder.save()

            return JsonResponse({
                'code': 200,
                'msg': '保单信息修改成功'
            })

        except Policy.DoesNotExist:
            return JsonResponse({
                'code': 404,
                'msg': '保单不存在'
            })
        except Exception as e:
            return JsonResponse({
                'code': 500,
                'msg': f'修改保单信息失败: {str(e)}'
            })

