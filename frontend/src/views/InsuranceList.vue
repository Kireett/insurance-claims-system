<template>
    <div class="insurance-container">
        <!-- 搜索和分类筛选区域 -->
        <div class="search-filter fixed top-0 left-0 right-0 bg-white p-4 shadow-md z-10">
            <el-row :gutter="16">
                <el-col :span="10">
                    <el-input v-model="searchQuery" placeholder="搜索保险名称或描述" clearable>
                        <template #append>
                            <el-button @click="filterInsurances">搜索</el-button>
                        </template>
                    </el-input>
                </el-col>
                <el-col :span="10">
                    <el-select v-model="selectedCategory" placeholder="选择保险分类" @change="filterInsurances">
                        <el-option label="全部" value=""></el-option>
                        <el-option v-for="category in uniqueCategories" :key="category" :label="category" :value="category"></el-option>
                    </el-select>
                </el-col>
            </el-row>
        </div>

        <!-- 保险列表 -->
        <div class="mt-20">
            <el-descriptions
                    v-for="insurance in filteredInsurances"
                    :key="insurance.id"
                    :title="insurance.name"
                    direction="vertical"
                    border
                    style="margin-top: 20px"
            >
                <!-- 保险公司 -->
                <el-descriptions-item label="保险公司">
                    <el-tag type="info">{{ insurance.company }}</el-tag>
                </el-descriptions-item>

                <!-- 保险分类 -->
                <el-descriptions-item label="分类">{{ insurance.category }}</el-descriptions-item>

                <!-- 保险描述（简版） -->
                <el-descriptions-item label="保障内容" :span="2">
                    {{ insurance.description.substring(0, 50) }}...
                    <el-popover
                            placement="right"
                            width="400"
                            trigger="hover">
                        <div style="line-height: 1.6">
                            <h4>{{ insurance.name }}</h4>
                            <p>{{ insurance.description }}</p>
                            <p v-if="insurance.benefits"><strong>特别福利：</strong>{{ insurance.benefits }}</p>
                        </div>
                        <el-button slot="reference" type="text" size="mini">查看详情</el-button>
                    </el-popover>
                </el-descriptions-item>

                <!-- 价格和评分 -->
                <el-descriptions-item label="价格">
                    <el-tag type="success">{{ insurance.price }} 元</el-tag>
                    <span v-if="insurance.premium_type">({{ insurance.premium_type }})</span>
                </el-descriptions-item>

                <el-descriptions-item label="用户评分">
                    <el-rate
                            v-model="insurance.rating"
                            disabled
                            show-score
                            text-color="#ff9900"
                            score-template="{value} 分">
                    </el-rate>
                </el-descriptions-item>

                <!-- 保险期限和适用年龄 -->
                <el-descriptions-item label="保险期限">{{ insurance.duration }}天</el-descriptions-item>
                <el-descriptions-item label="适用年龄">
                    {{ insurance.min_age }}-{{ insurance.max_age }}岁
                </el-descriptions-item>

                <!-- 理赔信息 -->
                <el-descriptions-item label="理赔成功率">
                    <el-progress
                            :percentage="insurance.claim_settlement_rate"
                            :color="insurance.claim_settlement_rate > 95? '#67C23A' :
                       (insurance.claim_settlement_rate > 85? '#E6A23C' : '#F56C6C')"
                            :format="format => `${format}%`">
                    </el-progress>
                </el-descriptions-item>
                <el-descriptions-item label="平均理赔时间">
                    {{ insurance.average_processing_time }}天
                </el-descriptions-item>

                <!-- 购买按钮 -->
                <el-descriptions-item label="操作">
                    <el-button
                            type="primary"
                            @click="openPolicyForm(insurance)"
                            style="width: 100px">
                        立即投保
                    </el-button>
                    <el-popover
                            placement="top"
                            width="200"
                            trigger="hover">
                        <div style="line-height: 1.6">
                            <p><strong>保单号前缀：</strong>{{ insurance.policy_number_prefix }}</p>
                            <p><strong>适用地区：</strong>{{ insurance.region }}</p>
                        </div>
                        <el-button slot="reference" type="text" size="mini">更多信息</el-button>
                    </el-popover>
                </el-descriptions-item>
            </el-descriptions>

            <!-- 查询结果为空时的提示 -->
            <el-empty v-if="filteredInsurances.length === 0" description="未找到相关保险" />
        </div>

        <!-- 投保表单对话框 -->
        <el-dialog
                title="填写投保信息"
                v-model="policyFormVisible"
                width="60%"
                @close="resetPolicyForm"
        >
            <!-- 增大 label-width -->
            <el-form :model="policyForm" label-width="150px" :rules="policyFormRules" ref="policyForm">
                <el-row :gutter="16">
                    <el-col :span="12">
                        <el-form-item label="投保人姓名" prop="holder_name" class="no-wrap-label">
                            <el-input v-model="policyForm.holder_name"></el-input>
                        </el-form-item>
                        <el-form-item label="投保人身份证号" prop="holder_id_card" class="no-wrap-label">
                            <el-input v-model="policyForm.holder_id_card"></el-input>
                        </el-form-item>
                        <el-form-item label="被保人姓名" prop="insured_name" class="no-wrap-label">
                            <el-input v-model="policyForm.insured_name"></el-input>
                        </el-form-item>
                        <el-form-item label="被保人身份证号" prop="insured_id_card" class="no-wrap-label">
                            <el-input v-model="policyForm.insured_id_card"></el-input>
                        </el-form-item>
                        <el-form-item label="受益人姓名" prop="beneficiary_name" class="no-wrap-label">
                            <el-input v-model="policyForm.beneficiary_name"></el-input>
                        </el-form-item>
                        <el-form-item label="验证码" prop="verification_code" class="no-wrap-label">
                            <el-input
                                    v-model="policyForm.verification_code"
                                    placeholder="请输入验证码"
                                    style="width: 150px; margin-right: 10px"
                            ></el-input>
                            <img
                                    :src="verificationCodeUrl"
                                    @click="refreshVerificationCode"
                                    alt="验证码"
                                    style="height: 40px; cursor: pointer; vertical-align: middle"
                            >
                            <el-button
                                    type="text"
                                    @click="refreshVerificationCode"
                                    :disabled="countdown > 0"
                                    style="margin-left: 10px"
                            >
                                {{ countdown > 0? `${countdown}秒后失效` : '刷新验证码' }}
                            </el-button>
                        </el-form-item>
                    </el-col>
                    <el-col :span="12">
                        <el-form-item label="投保人联系方式" prop="holder_contact" class="no-wrap-label">
                            <el-input v-model="policyForm.holder_contact"></el-input>
                        </el-form-item>
                        <el-form-item label="投保人地址" prop="holder_address" class="no-wrap-label">
                            <el-input v-model="policyForm.holder_address"></el-input>
                        </el-form-item>
                        <el-form-item label="被保人健康状况" prop="insured_health_status" class="no-wrap-label">
                            <el-select v-model="policyForm.insured_health_status" placeholder="请选择被保人健康状况">
                                <el-option label="健康良好" value="健康良好"></el-option>
                                <el-option label="有慢性疾病" value="有慢性疾病"></el-option>
                                <el-option label="有重大疾病史" value="有重大疾病史"></el-option>
                                <el-option label="其他" value="其他"></el-option>
                            </el-select>
                        </el-form-item>
                        <el-form-item label="受益人与被保人关系" prop="beneficiary_relationship" class="no-wrap-label">
                            <el-input v-model="policyForm.beneficiary_relationship"></el-input>
                        </el-form-item>
                    </el-col>
                </el-row>
            </el-form>
            <span slot="footer" class="dialog-footer">
                <el-button @click="policyFormVisible = false">取消</el-button>
                <el-button type="primary" @click="submitPolicyForm">提交</el-button>
            </span>
        </el-dialog>
    </div>
</template>

<script>
    import requestUtil from '@/util/request'
    import qs from 'qs'

    export default {
        data() {
            return {
                insurances: [],
                filteredInsurances: [],
                policyFormVisible: false,
                policyForm: {
                    holder_name: '',
                    holder_id_card: '',
                    holder_contact: '',
                    holder_address: '',
                    insured_name: '',
                    insured_id_card: '',
                    insured_health_status: '',
                    beneficiary_name: '',
                    beneficiary_relationship: '',
                    insurance_id: null,
                    verification_code: ''
                },
                searchQuery: '',
                selectedCategory: '',
                uniqueCategories: [],
                policyFormRules: {
                    holder_name: [
                        { required: true, message: '请输入投保人姓名', trigger: 'blur' }
                    ],
                    holder_id_card: [
                        { required: true, message: '请输入投保人身份证号', trigger: 'blur' },
                        { pattern: /^\d{17}[\dXx]$/, message: '请输入有效的身份证号', trigger: 'blur' }
                    ],
                    holder_contact: [
                        { required: true, message: '请输入投保人联系方式', trigger: 'blur' },
                        { pattern: /^\d{11}$/, message: '请输入11位手机号', trigger: 'blur' }
                    ],
                    holder_address: [
                        { required: true, message: '请输入投保人地址', trigger: 'blur' }
                    ],
                    insured_name: [
                        { required: true, message: '请输入被保人姓名', trigger: 'blur' }
                    ],
                    insured_id_card: [
                        { required: true, message: '请输入被保人身份证号', trigger: 'blur' },
                        { pattern: /^\d{17}[\dXx]$/, message: '请输入有效的身份证号', trigger: 'blur' }
                    ],
                    insured_health_status: [
                        { required: true, message: '请选择被保人健康状况', trigger: 'change' }
                    ],
                    beneficiary_name: [
                        { required: true, message: '请输入受益人姓名', trigger: 'blur' }
                    ],
                    beneficiary_relationship: [
                        { required: true, message: '请输入受益人与被保人关系', trigger: 'blur' }
                    ],
                    verification_code: [
                        { required: true, message: '请输入验证码', trigger: 'blur' }
                    ]
                },
                verificationCodeUrl: '/user/verification_code/',
                verificationCodeToken: '',
                countdown: 0,
                countdownInterval: null
            };
        },
        created() {
            const storedInsurances = window.sessionStorage.getItem("insurance");
            if (storedInsurances) {
                this.insurances = JSON.parse(storedInsurances);
                this.filteredInsurances = this.insurances;
                this.getUniqueCategories();
            }
        },
        methods: {
            getUniqueCategories() {
                const categories = this.insurances.map(insurance => insurance.category);
                this.uniqueCategories = [...new Set(categories)];
            },
            filterInsurances() {
                this.filteredInsurances = this.insurances.filter(insurance => {
                    const nameMatch = insurance.name.includes(this.searchQuery);
                    const descriptionMatch = insurance.description.includes(this.searchQuery);
                    const categoryMatch = this.selectedCategory === '' || insurance.category === this.selectedCategory;
                    return (nameMatch || descriptionMatch) && categoryMatch;
                });
            },
            openPolicyForm(insurance) {
                console.log('打开表单，当前保险 ID:', insurance.id);
                console.log('policyFormVisible 当前值:', this.policyFormVisible);
                this.policyForm.insurance_id = insurance.id;
                this.policyFormVisible = true;
                this.$forceUpdate();
                console.log('policyFormVisible 修改后值:', this.policyFormVisible);
            },
            async submitPolicyForm() {
                this.$refs.policyForm.validate(async (valid) => {
                    if (valid) {
                        try {
                            const currentUser = JSON.parse(sessionStorage.getItem('currentUser'));
                            const user_id = currentUser? currentUser.id : null;

                            if (!user_id) {
                                this.$message.error('用户未登录，请先登录');
                                return;
                            }

                            const verifyRes = await this.verifyVerificationCode();
                            if (!verifyRes.success) {
                                this.$message.error(verifyRes.message);
                                this.refreshVerificationCode();
                                return;
                            }

                            this.policyForm.user_id = user_id;
                            let result = await requestUtil.post("user/policy_holder/create?" + qs.stringify(this.policyForm));

                            if (result.data.code === 200) {
                                this.$message.success('投保成功！');
                                this.policyFormVisible = false;

                                this.$router.push({
                                    path: '/payment',
                                    query: {
                                        policy_number: result.data.data.policy_number,
                                        premium: result.data.data.premium,
                                        insurance_name: result.data.data.insurance_name
                                    }
                                });
                            } else {
                                this.$message.error(result.data.info || '投保失败，请重试');
                                this.refreshVerificationCode();
                            }
                        } catch (error) {
                            this.$message.error('投保失败，请重试');
                            console.error(error);
                            this.refreshVerificationCode();
                        }
                    } else {
                        this.$message.error('请填写完整且有效的信息');
                        this.refreshVerificationCode();
                    }
                });
            },
            async verifyVerificationCode() {
                try {
                    const verifyRes = await requestUtil.post("user/verify_code/", qs.stringify(this.policyForm));
                    if (verifyRes.data.code === 200) {
                        return { success: true };
                    } else {
                        return { success: false, message: '验证码错误!' };
                    }
                } catch (error) {
                    console.error('验证码验证失败:', error);
                    return { success: false, message: '验证码验证失败，请重试' };
                }
            },
            resetPolicyForm() {
                if (this.countdownInterval) {
                    clearInterval(this.countdownInterval);
                }
                this.countdown = 0;
                this.policyForm = {
                    holder_name: '',
                    holder_id_card: '',
                    holder_contact: '',
                    holder_address: '',
                    insured_name: '',
                    insured_id_card: '',
                    insured_health_status: '',
                    beneficiary_name: '',
                    beneficiary_relationship: '',
                    insurance_id: null,
                    verification_code: ''
                };
            },
            refreshVerificationCode() {
                this.verificationCodeUrl = `http://127.0.0.1:8000/user/verification_code?t=${Date.now()}`;
                console.log('验证码图片 URL:', this.verificationCodeUrl);
                this.policyForm.verification_code = '';
                this.startCountdown();
            },
            startCountdown() {
                this.countdown = 60;
                this.countdownInterval = setInterval(() => {
                    if (this.countdown <= 0) {
                        clearInterval(this.countdownInterval);
                        return;
                    }
                    this.countdown--;
                }, 1000);
            }
        }
    };
</script>

<style scoped>
    .mt-20 {
        margin-top: 5rem;
    }

    .no-wrap-label.el-form-item__label {
        white-space: nowrap;
    }
</style>