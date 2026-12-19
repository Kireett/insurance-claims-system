from django.urls import path

from user.views import LoginView, PolicyHolderCreateView, UserPolicyListView, CancelPolicyView, PaymentCreateView, \
    VerificationCodeView, VerifyCodeView, ClaimCreateView, ClaimUploadView, ClaimListView, CancelClaimView, UserSearchView,  \
    UserDeleteView, PolicyDeleteView, PolicySearchView, ClaimSearchView, ClaimApproveView, ClaimRejectView, PaymentCancelView, \
    PolicyRenewView, PolicyUpdateView, LogoutView, ClaimStartReviewView, ClaimPayView, AuditLogListView


urlpatterns = [
    path('login', LoginView.as_view(), name='login'),  # 登录
    path('policy_holder/create', PolicyHolderCreateView.as_view(), name='policy_holder_create'),  # 创建投保人表单
    path('payment/create', PaymentCreateView.as_view(), name='payment_create'),  # 支付
    path('payment/cancel/<str:policy_number>', PaymentCancelView.as_view(), name='payment_cancel'),  # 支付取消
    path('policy/renew/<int:policy_id>', PolicyRenewView.as_view(), name='policy_renew'),  # 续保
    path('policy/update/<int:policy_id>', PolicyUpdateView.as_view(), name='policy_update'),  # 修改保单信息
    path('claim/create', ClaimCreateView.as_view(), name='claim_create'),  # 申请理赔
    path('claim/upload', ClaimUploadView.as_view(), name='upload'),  # 理赔文件上传
    path('policy_list/<int:user_id>/', UserPolicyListView.as_view(), name='user_policies'),  # 个人保险列表
    path('claim_list/<int:user_id>/', ClaimListView.as_view(), name='user_claims'),  # 个人理赔列表
    path('cancel_claim/<int:claim_id>/', CancelClaimView.as_view(), name='cancel_claims'),
    path('policy_list/cancel/<int:policy_id>/', CancelPolicyView.as_view(), name='cancel_policy'),
    path('verification_code/', VerificationCodeView.as_view(), name='verification_code'),
    path('verify_code/', VerifyCodeView.as_view(), name='verify_code'),
    path('search/', UserSearchView.as_view(), name='user-search'),
    path('delete/<int:user_id>/', UserDeleteView.as_view(), name='user-delete'),
    path('policy/search/', PolicySearchView.as_view(), name='policy-search'),
    path('policy/delete/<int:policy_id>/', PolicyDeleteView.as_view(), name='policy-delete'),
    path('claim/list/', ClaimSearchView.as_view(), name='claim-search'),
    path('claim/approve/<int:claim_id>/', ClaimApproveView.as_view(), name='claim-approve'),
    path('claim/reject/<int:claim_id>/', ClaimRejectView.as_view(), name='claim-reject'),
    path('claim/start-review/<int:claim_id>/', ClaimStartReviewView.as_view(), name='claim-start-review'),
    path('claim/pay/<int:claim_id>/', ClaimPayView.as_view(), name='claim-pay'),
    path('logout', LogoutView.as_view(), name='logout'),
    path('audit-logs/', AuditLogListView.as_view(), name='audit-logs'),
]
