<template>
    <div class="claim-container">
        <h3>申请理赔</h3>
        <el-form :model="claimForm" label-width="120px" ref="claimFormRef">
            <el-form-item label="保单号" prop="policyNumber" :rules="[{ required: true, message: '请选择保单号', trigger: 'change' }]">
                <el-select v-model="claimForm.policyNumber" placeholder="请选择保单号">
                    <el-option
                            v-for="policy in activePolicyList"
                            :key="policy.policy_number"
                            :label="policy.policy_number"
                            :value="policy.policy_number"
                    ></el-option>
                </el-select>
            </el-form-item>
            <el-form-item label="理赔类型" prop="claimType" :rules="[{ required: true, message: '请选择理赔类型', trigger: 'change' }]">
                <el-select v-model="claimForm.claimType" placeholder="请选择">
                    <el-option label="医疗理赔" value="医疗理赔"></el-option>
                    <el-option label="意外理赔" value="意外理赔"></el-option>
                    <el-option label="重病理赔" value="重病理赔"></el-option>
                </el-select>
            </el-form-item>
            <el-form-item label="理赔金额" prop="amount" :rules="[{ required: true, message: '请输入理赔金额', trigger: 'blur' }]">
                <el-input-number v-model="claimForm.amount" :min="0"></el-input-number>
                <div class="claim-amount-tip">
                    理赔金额计算方式：<br>
                    - 医疗理赔：在扣除免赔额后，按合同约定比例报销合理且必要的医疗费用。<br>
                    - 意外理赔：若造成伤残，按伤残等级对应比例乘以保额赔偿；若为身故，按保额全额赔偿。<br>
                    - 重病理赔：确诊合同约定重大疾病，一次性给付约定保额。
                </div>
            </el-form-item>
            <el-form-item label="事故日期" prop="accidentDate" :rules="[{ required: true, message: '请选择事故日期', trigger: 'change' }]">
                <el-date-picker
                        v-model="claimForm.accidentDate"
                        type="date"
                        placeholder="选择事故日期">
                </el-date-picker>
            </el-form-item>
            <el-form-item label="事故描述" prop="description" :rules="[{ required: true, message: '请输入事故描述', trigger: 'blur' }]">
                <el-input type="textarea" v-model="claimForm.description"></el-input>
            </el-form-item>
            <el-form-item label="证明材料">
                <el-upload
                        action="http://127.0.0.1:8000/user/claim/upload"
                        :with-credentials="true"
                        multiple
                        :limit="5"
                        :on-exceed="handleExceed"
                        :file-list="fileList"
                        :on-success="handleUploadSuccess"
                        :on-error="handleUploadError"
                        :on-remove="handleRemove"
                        :before-upload="beforeUpload"
                        list-type="picture-card">
                    <el-button type="primary">点击上传</el-button>
                </el-upload>
                <div class="claim-material-tip">
                    需提交的材料：<br>
                    - 医疗理赔：医疗费用发票、诊断证明、病历等。<br>
                    - 意外理赔：事故证明、伤残鉴定报告（如有伤残）等。<br>
                    - 重病理赔：诊断证明、病历、检查报告等。<br>
                    支持jpg/png/pdf格式，大小不超过5MB
                </div>
            </el-form-item>
            <el-form-item>
                <el-button type="primary" @click="submitClaim">提交申请</el-button>
                <el-button @click="resetForm">重置</el-button>
            </el-form-item>
        </el-form>
    </div>
</template>

<script>
    import { ElMessage } from 'element-plus';
    import requestUtil from '@/util/request';
    import qs from "qs";

    export default {
        name: 'Claim',
        data() {
            return {
                claimForm: {
                    policyNumber: '',
                    claimType: '',
                    amount: 0,
                    accidentDate: null,
                    description: ''
                },
                fileList: [], // 存储已上传的文件列表
                uploadedFiles: [], // 存储已成功上传的文件信息
                activePolicyList: [] // 存储生效中保单列表
            };
        },
        async mounted() {
            const currentUser = JSON.parse(sessionStorage.getItem('currentUser'));
            if (!currentUser?.id) {
                ElMessage.error('请先登录');
                return;
            }

            const res = await requestUtil.get(`user/policy_list/${currentUser.id}`);
            if (res.data.code == 200) {
                this.activePolicyList = res.data.data.filter(policy => policy.status === 'active');
            } else {
                ElMessage.error(res.data.msg || '获取保单列表失败');
            }
        },
        methods: {
            async submitClaim() {
                try {
                    // 验证表单
                    await this.$refs.claimFormRef.validate();

                    // 检查是否上传了文件
                    if (this.uploadedFiles.length === 0) {
                        ElMessage.warning('请上传证明材料');
                        return;
                    }

                    // 转换日期格式
                    let formattedDate = null;
                    if (this.claimForm.accidentDate) {
                        const date = new Date(this.claimForm.accidentDate);
                        const year = date.getFullYear();
                        const month = String(date.getMonth() + 1).padStart(2, '0');
                        const day = String(date.getDate()).padStart(2, '0');
                        formattedDate = `${year}-${month}-${day}`;
                    }

                    // 构建请求数据
                    const formData = new FormData();
                    formData.append('policyNumber', this.claimForm.policyNumber);
                    formData.append('claimType', this.claimForm.claimType);
                    formData.append('amount', this.claimForm.amount);
                    formData.append('accidentDate', formattedDate);
                    formData.append('description', this.claimForm.description);

                    const currentUser = JSON.parse(sessionStorage.getItem('currentUser'));
                    formData.append('user_id', currentUser.id);

                    // 添加文件到FormData
                    this.uploadedFiles.forEach(file => {
                        formData.append('files', file.raw);
                    });

                    const response = await requestUtil.post('user/claim/create', formData);

                    if (response.data.code === 200) {
                        ElMessage.success('理赔申请已提交');
                        this.resetForm();
                    } else {
                        ElMessage.error(response.data.info || '提交失败');
                    }
                } catch (error) {
                    if (error.name !== 'ValidationError') {
                        ElMessage.error('网络错误，请稍后重试');
                        console.error(error);
                    }
                }
            },

            // 文件上传成功回调
            handleUploadSuccess(response, file, fileList) {
                this.fileList = fileList;
                this.uploadedFiles.push(file);
                ElMessage.success(`${file.name} 上传成功`);
            },

            // 文件上传失败回调
            handleUploadError(err, file, fileList) {
                ElMessage.error(`${file.name} 上传失败: ${err.message}`);
                this.fileList = fileList;
            },

            // 文件移除回调
            handleRemove(file, fileList) {
                this.fileList = fileList;
                this.uploadedFiles = this.uploadedFiles.filter(f => f.uid !== file.uid);
                ElMessage.success(`${file.name} 已移除`);
            },

            // 上传前校验
            beforeUpload(file) {
                const isLt5M = file.size / 1024 / 1024 < 5;
                const isAcceptType = ['image/jpeg', 'image/png', 'application/pdf'].includes(file.type);
                if (!isAcceptType) {
                    ElMessage.error('只支持jpg/png/pdf格式!');
                }
                if (!isLt5M) {
                    ElMessage.error('文件大小不能超过5MB!');
                }
                return isAcceptType && isLt5M;
            },

            handleExceed(files, fileList) {
                ElMessage.warning(`最多上传5个文件，您选择了 ${files.length} 个文件，共 ${files.length + fileList.length} 个文件`);
            },

            // 重置表单
            resetForm() {
                this.$refs.claimFormRef.resetFields();
                this.fileList = [];
                this.uploadedFiles = [];
            }
        }
    };
</script>

<style scoped>
    .claim-container {
        padding: 20px;
        background: #fff;
        border-radius: 4px;
        box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);
        max-width: 800px;
        margin: 0 auto;
    }

    .el-upload__tip {
        font-size: 12px;
        color: #909399;
        margin-top: 7px;
    }

    .claim-amount-tip {
        font-size: 12px;
        color: #909399;
        margin-top: 5px;
    }

    .claim-material-tip {
        font-size: 12px;
        color: #909399;
        margin-top: 5px;
    }
</style>
