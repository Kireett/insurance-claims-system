from datetime import timedelta

from django.db import models
from rest_framework import serializers
from django.utils import timezone


# Create your models here.
def default_policy_end_date():
    """Default policy expiry is computed per record instead of frozen at import time."""
    return timezone.localdate() + timedelta(days=365)


class SysUser(models.Model):
    ROLE_POLICYHOLDER = "policyholder"
    ROLE_ADJUSTER = "adjuster"
    ROLE_ADMIN = "admin"
    ROLE_CHOICES = [
        (ROLE_POLICYHOLDER, "投保人/普通用户"),
        (ROLE_ADJUSTER, "理赔员"),
        (ROLE_ADMIN, "管理员"),
    ]

    id = models.AutoField(primary_key=True)
    username = models.CharField(max_length=100, unique=True, verbose_name="用户名")
    password = models.CharField(max_length=100, verbose_name="密码")
    phonenumber = models.CharField(max_length=11, null=True, verbose_name="手机号码")
    is_admin = models.BooleanField(default=False, verbose_name="是否为管理员")
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_POLICYHOLDER, verbose_name="角色")
    policyholder_name = models.CharField(max_length=100, null=True, verbose_name="投保人姓名")
    policyholder_id_number = models.CharField(max_length=18, null=True, verbose_name="投保人身份证号")
    policyholder_email = models.EmailField(null=True, verbose_name="投保人邮箱")

    class Meta:
        db_table = "sys_user"


class SysUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = SysUser
        fields = ['id', 'username', 'phonenumber', 'is_admin', 'role', 'policyholder_name',
                  'policyholder_id_number', 'policyholder_email']
        read_only_fields = fields


class Insurance(models.Model):
    # 基本信息
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=255, verbose_name="保险名称")
    description = models.TextField(verbose_name="描述")
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="价格")
    image_url = models.CharField(max_length=255, verbose_name="图片链接")

    # 分类信息
    category = models.CharField(max_length=100, verbose_name="分类", default="其他")  # 保险分类（如健康、车辆、旅行等）
    company = models.CharField(max_length=255, verbose_name="保险公司", default="未知公司")  # 保险公司名称

    # 时间信息
    duration = models.IntegerField(verbose_name="保险期限（天）", default=365)  # 保险期限，单位为天
    start_date = models.DateField(verbose_name="生效日期", null=True, blank=True)  # 保险生效日期
    end_date = models.DateField(verbose_name="失效日期", null=True, blank=True)  # 保险失效日期

    # 状态信息
    is_active = models.BooleanField(verbose_name="是否有效", default=True)  # 保险是否有效
    created_at = models.DateTimeField(default=timezone.now, verbose_name="创建时间")  # 创建时间
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新时间")  # 更新时间

    # 适用条件
    min_age = models.IntegerField(verbose_name="最小年龄", default=0)  # 适用最小年龄
    max_age = models.IntegerField(verbose_name="最大年龄", default=100)  # 适用最大年龄
    region = models.CharField(max_length=100, verbose_name="适用地区", default="全国")  # 适用地区

    # 条款与流程
    terms_and_conditions = models.TextField(verbose_name="条款与条件", null=True, blank=True)  # 保险条款
    claim_process = models.TextField(verbose_name="理赔流程", null=True, blank=True)  # 理赔流程说明

    # 统计信息
    total_sold = models.IntegerField(verbose_name="销售总量", default=0)  # 保险销售总量
    rating = models.DecimalField(max_digits=3, decimal_places=2, verbose_name="评分", default=0.0)  # 保险评分（0-5 分）

    # 其他信息
    benefits = models.TextField(verbose_name="保险福利", null=True, blank=True)  # 保险福利（如折扣、赠品等）
    exclusions = models.TextField(verbose_name="除外责任", null=True, blank=True)  # 保险除外责任
    premium_type = models.CharField(max_length=50, verbose_name="保费类型", default="年付")  # 保费类型（如月付、年付等）
    policy_number_prefix = models.CharField(max_length=50, verbose_name="保单号前缀", default="INS")  # 保单号前缀

    claim_settlement_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0, verbose_name="理赔成功率")
    average_processing_time = models.IntegerField(default=0, verbose_name="平均处理天数")

    class Meta:
        db_table = "insurance"
        verbose_name = "保险"
        verbose_name_plural = "保险"


class InsuranceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Insurance
        fields = '__all__'


class PolicyHolder(models.Model):
    id = models.AutoField(primary_key=True)
    user = models.ForeignKey('SysUser', on_delete=models.CASCADE, related_name='policy_holders', verbose_name="用户")
    insurance = models.ForeignKey('Insurance', on_delete=models.CASCADE, related_name='policy_holders', verbose_name="保险")
    holder_name = models.CharField(max_length=255, verbose_name="投保人姓名")
    holder_id_card = models.CharField(max_length=20, verbose_name="投保人身份证号")
    holder_contact = models.CharField(max_length=20, verbose_name="投保人联系方式", null=True, blank=True)
    holder_address = models.CharField(max_length=255, verbose_name="投保人地址", null=True, blank=True)
    insured_name = models.CharField(max_length=255, verbose_name="被保人姓名")
    insured_id_card = models.CharField(max_length=20, verbose_name="被保人身份证号")
    insured_health_status = models.TextField(verbose_name="被保人健康状况", null=True, blank=True)
    beneficiary_name = models.CharField(max_length=255, verbose_name="受益人姓名", null=True, blank=True)
    beneficiary_relationship = models.CharField(max_length=100, verbose_name="受益人与被保人关系", null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")

    class Meta:
        db_table = "policy_holder"
        verbose_name = "投保人"
        verbose_name_plural = "投保人"


class PolicyHolderSerializer(serializers.ModelSerializer):
    class Meta:
        model = PolicyHolder
        fields = '__all__'


class Policy(models.Model):
    id = models.AutoField(primary_key=True)
    policy_number = models.CharField(max_length=100, unique=True, verbose_name="保单号")
    user = models.ForeignKey('SysUser', on_delete=models.CASCADE, verbose_name="用户")
    insurance = models.ForeignKey('Insurance', on_delete=models.CASCADE, verbose_name="保险")
    policy_holder = models.ForeignKey('PolicyHolder', on_delete=models.CASCADE, verbose_name="投保人")
    start_date = models.DateField(default=timezone.now, verbose_name="保单生效日期")
    end_date = models.DateField(default=default_policy_end_date, verbose_name="保单失效日期")
    premium = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="实际保费")
    status = models.CharField(
        max_length=20,
        choices=[
            ('pending', '待支付'),
            ('active', '生效中'),
            ('expired', '已过期'),
            ('cancelled', '已取消')
        ],
        default='pending',
        verbose_name="保单状态"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")
    renewal_count = models.IntegerField(default=0, verbose_name="续保次数")
    auto_renewal = models.BooleanField(default=False, verbose_name="自动续保")

    class Meta:
        db_table = "policy"
        verbose_name = "保单"
        verbose_name_plural = "保单"

    def __str__(self):
        return f"{self.policy_number} - {self.user.username}"


class PolicySerializer(serializers.ModelSerializer):
    class Meta:
        model = Policy
        fields = '__all__'


class Claim(models.Model):
    id = models.AutoField(primary_key=True)
    claim_number = models.CharField(max_length=100, unique=True, verbose_name="理赔编号")
    policy = models.ForeignKey(Policy, on_delete=models.CASCADE, verbose_name="关联保单")
    user = models.ForeignKey(SysUser, on_delete=models.CASCADE, verbose_name="申请人")

    # 理赔信息
    claim_type = models.CharField(max_length=100, verbose_name="理赔类型")
    incident_date = models.DateField(verbose_name="事故日期")
    incident_description = models.TextField(verbose_name="事故描述")
    amount_claimed = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="索赔金额")

    # 状态跟踪
    status = models.CharField(
        max_length=20,
        choices=[
            ('submitted', '已提交'),
            ('under_review', '审核中'),
            ('approved', '已通过'),
            ('rejected', '已拒绝'),
            ('paid', '已赔付'),
            ('cancelled', '已取消')
        ],
        default='submitted',
        verbose_name="理赔状态"
    )

    # 文档资料
    documents = models.JSONField(default=list, verbose_name="证明材料")  # 存储文件路径列表

    # 时间信息
    submitted_at = models.DateTimeField(auto_now_add=True, verbose_name="提交时间")
    processed_at = models.DateTimeField(null=True, blank=True, verbose_name="处理时间")

    # 审核信息
    reviewer_notes = models.TextField(null=True, blank=True, verbose_name="审核意见")

    class Meta:
        db_table = "claim"
        ordering = ['-submitted_at']


class AuditLog(models.Model):
    """关键业务操作留痕：谁、在什么时候、对哪条数据做了什么。"""

    actor = models.ForeignKey(SysUser, null=True, blank=True, on_delete=models.SET_NULL, related_name="audit_logs", verbose_name="操作人")
    actor_name = models.CharField(max_length=100, blank=True, default="", verbose_name="操作人账号快照")
    actor_role = models.CharField(max_length=20, blank=True, default="", verbose_name="操作时角色")
    action = models.CharField(max_length=50, db_index=True, verbose_name="操作类型")
    target_type = models.CharField(max_length=50, blank=True, default="", verbose_name="对象类型")
    target_id = models.CharField(max_length=100, blank=True, default="", verbose_name="对象编号")
    detail = models.JSONField(default=dict, blank=True, verbose_name="变更摘要")
    ip_address = models.GenericIPAddressField(null=True, blank=True, verbose_name="来源IP")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True, verbose_name="操作时间")

    class Meta:
        db_table = "audit_log"
        ordering = ['-created_at', '-id']
        verbose_name = "操作日志"
        verbose_name_plural = "操作日志"


class ClaimSerializer(serializers.ModelSerializer):
    class Meta:
        model = Claim
        fields = '__all__'
