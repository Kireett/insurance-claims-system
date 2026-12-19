# -*- coding: utf-8 -*-
"""Populate a local/demo database with clearly-labelled synthetic records."""
from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.contrib.auth.hashers import make_password
from django.utils import timezone

from user.models import Claim, Insurance, Policy, PolicyHolder, SysUser


class Command(BaseCommand):
    help = "Create synthetic demo accounts, products, a policy and a claim for local evaluation."

    def handle(self, *args, **options):
        now = timezone.now()
        admin, _ = SysUser.objects.update_or_create(
            username="admin",
            defaults=dict(password=make_password("Admin@123456"), is_admin=True, role=SysUser.ROLE_ADMIN, phonenumber="13800000001",
                          policyholder_name="演示管理员", policyholder_email="admin@demo.local"),
        )
        adjuster, _ = SysUser.objects.update_or_create(
            username="adjuster",
            defaults=dict(password=make_password("Adjuster@123456"), is_admin=False, role=SysUser.ROLE_ADJUSTER,
                          phonenumber="13800000003", policyholder_name="演示理赔员", policyholder_email="adjuster@demo.local"),
        )
        demo, _ = SysUser.objects.update_or_create(
            username="demo",
            defaults=dict(password=make_password("Demo@123456"), is_admin=False, role=SysUser.ROLE_POLICYHOLDER, phonenumber="13800000002",
                          policyholder_name="演示用户", policyholder_id_number="DEMO-ID-0001",
                          policyholder_email="demo@demo.local"),
        )

        products = [
            dict(name="安心重大疾病保险", category="重疾险", company="星河保险（演示）", price=Decimal("3999.00"),
                 description="覆盖120种重大疾病与60种轻症，确诊符合约定即赔，含身故责任，保障终身。",
                 duration=365 * 30, min_age=18, max_age=55, region="全国",
                 terms_and_conditions="等待期180天；轻症赔付上限为基本保额的30%；具体以保险条款为准。",
                 claim_process="准备二级及以上医院诊断证明、病理报告等材料，在系统提交理赔申请。",
                 total_sold=1280, rating=Decimal("4.80"), benefits="含重疾绿色通道、保费豁免服务",
                 exclusions="艾滋病、遗传性疾病等不在保障范围内。", premium_type="年付", policy_number_prefix="CI",
                 claim_settlement_rate=Decimal("98.50"), average_processing_time=7, is_active=True),
            dict(name="悦享百万医疗险", category="医疗险", company="星河保险（演示）", price=Decimal("365.00"),
                 description="年度保额400万元，覆盖住院医疗、特殊门诊、质子重离子治疗。",
                 duration=365, min_age=0, max_age=65, region="全国",
                 terms_and_conditions="一般医疗年免赔额1万元，经社保结算后按约定比例赔付。",
                 claim_process="出院后在线提交发票、费用清单、出院小结等材料。",
                 total_sold=5800, rating=Decimal("4.90"), benefits="含住院费用垫付、二次诊疗意见",
                 exclusions="既往症、美容整形及条款约定的免责情形。", premium_type="年付", policy_number_prefix="MED",
                 claim_settlement_rate=Decimal("97.20"), average_processing_time=5, is_active=True),
            dict(name="守护综合意外险", category="意外险", company="星河保险（演示）", price=Decimal("199.00"),
                 description="覆盖意外身故、伤残及意外医疗，包含日常通勤、运动和旅行风险。",
                 duration=365, min_age=16, max_age=60, region="全国",
                 terms_and_conditions="意外医疗免赔额100元，赔付比例80%，高风险运动属于免责范围。",
                 claim_process="事故发生后尽快报案，上传病历、医疗票据及事故证明。",
                 total_sold=8600, rating=Decimal("4.70"), benefits="含紧急医疗救援及意外住院津贴",
                 exclusions="高风险运动、醉酒驾驶及故意行为。", premium_type="年付", policy_number_prefix="ACC",
                 claim_settlement_rate=Decimal("96.80"), average_processing_time=3, is_active=True),
            dict(name="畅行交通意外险", category="意外险", company="星河保险（演示）", price=Decimal("59.00"),
                 description="保障航空、轨道交通、轮船及公共汽车等公共交通事故风险。",
                 duration=365, min_age=18, max_age=70, region="全国",
                 terms_and_conditions="仅保障乘坐商业运营公共交通工具期间发生的意外事故。",
                 claim_process="提交有效车票或乘机凭证、事故证明及医疗资料。",
                 total_sold=4200, rating=Decimal("4.60"), benefits="含意外身故/伤残保障及医疗费用补偿",
                 exclusions="自驾车、无证驾驶、非商业运营车辆不保。", premium_type="年付", policy_number_prefix="TRV",
                 claim_settlement_rate=Decimal("95.50"), average_processing_time=4, is_active=True),
        ]
        for item in products:
            Insurance.objects.update_or_create(name=item["name"], defaults=item)

        product = Insurance.objects.get(name="悦享百万医疗险")
        holder, _ = PolicyHolder.objects.update_or_create(
            user=demo, holder_name="演示用户",
            defaults=dict(insurance=product, holder_id_card="DEMO-ID-0001", holder_contact="13800000002",
                          holder_address="演示地址", insured_name="演示用户", insured_id_card="DEMO-ID-0001",
                          insured_health_status="健康", beneficiary_name="演示受益人", beneficiary_relationship="配偶"),
        )
        policy, _ = Policy.objects.update_or_create(
            policy_number="POLDEMO20260001",
            defaults=dict(user=demo, insurance=product, policy_holder=holder, start_date=now.date(),
                          end_date=now.date() + timedelta(days=365), premium=Decimal("365.00"), status="active",
                          renewal_count=0, auto_renewal=False),
        )
        Claim.objects.update_or_create(
            claim_number="CLMDEMO20260001",
            defaults=dict(policy=policy, user=demo, claim_type="住院医疗", incident_date=now.date() - timedelta(days=3),
                          incident_description="因急性肠胃炎住院治疗，已上传费用清单及出院小结（演示数据）。",
                          amount_claimed=Decimal("1280.50"), status="submitted", documents=[]),
        )
        self.stdout.write(self.style.SUCCESS(
            "Demo data ready: users=%d insurances=%d policies=%d claims=%d"
            % (SysUser.objects.count(), Insurance.objects.count(), Policy.objects.count(), Claim.objects.count())
        ))
        self.stdout.write("Admin: admin / Admin@123456 ; user: demo / Demo@123456 (local demo only)")
        self.stdout.write("Adjuster: adjuster / Adjuster@123456 (local demo only)")
