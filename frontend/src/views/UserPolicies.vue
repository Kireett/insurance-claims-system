<template>
    <div class="policy-container p-6 bg-white rounded-lg shadow-md">
        <!-- 标题部分，调整字体大小 -->
        <h3 class="text-xl font-bold mb-2 text-gray-800 text-center">我的保单列表</h3>

        <!-- 排序和筛选区域，调整大小和间隙 -->
        <div class="flex justify-center mb-4 space-x-6">
            <el-input v-model="searchQuery" placeholder="搜索保单号" clearable @keyup.enter="searchPolicies" class="w-48">
                <template #prefix>
                    <i class="fa-solid fa-magnifying-glass text-gray-400"></i>
                </template>
            </el-input>
            <div class="flex space-x-6">
                <el-select v-model="filterStatus" placeholder="筛选状态" @change="filterPolicies" class="w-48">
                    <el-option label="全部" value=""></el-option>
                    <el-option label="待生效" value="pending"></el-option>
                    <el-option label="生效中" value="active"></el-option>
                    <el-option label="已过期" value="expired"></el-option>
                    <el-option label="已退保" value="cancelled"></el-option>
                </el-select>
            </div>
        </div>

        <!-- 数据加载状态提示 -->
        <div v-if="isLoading" class="text-center text-gray-500 py-8">
            <i class="fa-solid fa-spinner fa-spin"></i> 加载中...
        </div>
        <div v-else>
            <el-table :data="displayedPolicies" style="width: 100%" border stripe class="rounded-lg overflow-hidden">
                <el-table-column prop="policy_number" label="保单号" width="180" />
                <el-table-column prop="insurance_name" label="保险名称" />
                <el-table-column prop="start_date" label="生效日期" width="120" />
                <el-table-column prop="end_date" label="到期日期" width="120" />
                <el-table-column prop="premium" label="保费(元)" width="100" />
                <el-table-column prop="status" label="状态" width="100">
                    <template #default="{ row }">
                        <el-tag :type="getStatusType(row.status)" class="rounded-full px-3 py-1">
                            {{ getStatusText(row.status) }}
                        </el-tag>
                    </template>
                </el-table-column>
                <el-table-column label="操作" width="300">
                    <template #default="{ row }">
                        <el-button size="small" @click="viewPolicyDetail(row)" class="bg-blue-500 text-white hover:bg-blue-600 rounded-md">查看详情</el-button>
                        <el-button
                                size="small"
                                type="danger"
                                v-if="row.status === 'active'"
                                @click="cancelPolicy(row)"
                                class="bg-red-500 text-white hover:bg-red-600 rounded-md"
                        >退保</el-button>
                        <el-button
                                size="small"
                                type="primary"
                                v-if="row.status === 'pending'"
                                @click="goToPayment(row)"
                                class="bg-green-500 text-white hover:bg-green-600 rounded-md"
                        >支付</el-button>
                        <el-button
                                size="small"
                                type="warning"
                                v-if="row.status === 'pending'"
                                @click="editPolicy(row)"
                                class="bg-yellow-500 text-white hover:bg-yellow-600 rounded-md"
                        >修改</el-button>
                        <el-button
                                size="small"
                                type="success"
                                v-if="row.status === 'active'"
                                @click="renewPolicy(row)"
                                class="bg-green-600 text-white hover:bg-green-700 rounded-md"
                        >续保</el-button>
                    </template>
                </el-table-column>
            </el-table>

            <!-- 查询结果为空时的提示 -->
            <el-empty v-if="displayedPolicies.length === 0" description="未找到相关保单" class="py-8" />
        </div>

        <!-- 保单详情对话框 -->
        <el-dialog v-model="detailVisible" title="保单详情" width="50%" class="rounded-lg overflow-hidden">
            <template #title>
                <span class="text-lg font-bold text-gray-800">保单详情</span>
            </template>
            <div v-if="currentPolicy" class="p-6">
                <el-descriptions border column="2" class="text-gray-700">
                    <el-descriptions-item label="保单号">{{ currentPolicy.policy_number }}</el-descriptions-item>
                    <el-descriptions-item label="保险名称">{{ currentPolicy.insurance_name }}</el-descriptions-item>
                    <el-descriptions-item label="投保人">{{ currentPolicy.holder_name }}</el-descriptions-item>
                    <el-descriptions-item label="投保人联系方式">{{ currentPolicy.holder_contact }}</el-descriptions-item>
                    <el-descriptions-item label="投保人地址">{{ currentPolicy.holder_address }}</el-descriptions-item>
                    <el-descriptions-item label="被保人">{{ currentPolicy.insured_name }}</el-descriptions-item>
                    <el-descriptions-item label="被保人健康状态">{{ currentPolicy.insured_health_status }}</el-descriptions-item>
                    <el-descriptions-item label="受益人">{{ currentPolicy.beneficiary_name || '无' }}</el-descriptions-item>
                    <el-descriptions-item label="受益人关系">{{ currentPolicy.beneficiary_relationship || '无' }}</el-descriptions-item>
                    <el-descriptions-item label="生效日期">{{ currentPolicy.start_date }}</el-descriptions-item>
                    <el-descriptions-item label="到期日期">{{ currentPolicy.end_date }}</el-descriptions-item>
                    <el-descriptions-item label="保费">{{ currentPolicy.premium }}元</el-descriptions-item>
                    <el-descriptions-item label="状态">
                        <el-tag :type="getStatusType(currentPolicy.status)" class="rounded-full px-3 py-1">
                            {{ getStatusText(currentPolicy.status) }}
                        </el-tag>
                    </el-descriptions-item>
                </el-descriptions>
            </div>
            <template #footer>
                <el-button @click="detailVisible = false" class="bg-gray-300 text-gray-700 hover:bg-gray-400 rounded-md">关闭</el-button>
            </template>
        </el-dialog>

        <!-- 修改保单信息对话框 -->
        <el-dialog v-model="editVisible" title="修改保单信息" width="60%" class="rounded-lg overflow-hidden">
            <template #title>
                <span class="text-lg font-bold text-gray-800">修改保单信息</span>
            </template>
            <el-form :model="editedPolicy" label-width="150px" :rules="editPolicyRules" ref="editPolicyForm">
                <el-row :gutter="16">
                    <el-col :span="12">
                        <el-form-item label="保单号" prop="policy_number" class="no-wrap-label">
                            <el-input v-model="editedPolicy.policy_number" disabled></el-input>
                        </el-form-item>
                        <el-form-item label="保险名称" prop="insurance_name" class="no-wrap-label">
                            <el-input v-model="editedPolicy.insurance_name" disabled></el-input>
                        </el-form-item>
                        <el-form-item label="投保人" prop="holder_name" class="no-wrap-label">
                            <el-input v-model="editedPolicy.holder_name" disabled></el-input>
                        </el-form-item>
                        <el-form-item label="被保人" prop="insured_name" class="no-wrap-label">
                            <el-input v-model="editedPolicy.insured_name"></el-input>
                        </el-form-item>
                        <el-form-item label="受益人" prop="beneficiary_name" class="no-wrap-label">
                            <el-input v-model="editedPolicy.beneficiary_name"></el-input>
                        </el-form-item>
                    </el-col>
                    <el-col :span="12">
                        <el-form-item label="投保人联系方式" prop="holder_contact" class="no-wrap-label">
                            <el-input v-model="editedPolicy.holder_contact"></el-input>
                        </el-form-item>
                        <el-form-item label="投保人地址" prop="holder_address" class="no-wrap-label">
                            <el-input v-model="editedPolicy.holder_address"></el-input>
                        </el-form-item>
                        <el-form-item label="被保人健康状况" prop="insured_health_status" class="no-wrap-label">
                            <el-select v-model="editedPolicy.insured_health_status" placeholder="请选择被保人健康状况">
                                <el-option label="健康良好" value="健康良好"></el-option>
                                <el-option label="有慢性疾病" value="有慢性疾病"></el-option>
                                <el-option label="有重大疾病史" value="有重大疾病史"></el-option>
                                <el-option label="其他" value="其他"></el-option>
                            </el-select>
                        </el-form-item>
                        <el-form-item label="受益人与被保人关系" prop="beneficiary_relationship" class="no-wrap-label">
                            <el-input v-model="editedPolicy.beneficiary_relationship"></el-input>
                        </el-form-item>
                    </el-col>
                </el-row>
            </el-form>
            <span slot="footer" class="dialog-footer">
                <el-button @click="editVisible = false" class="bg-gray-300 text-gray-700 hover:bg-gray-400 rounded-md">取消</el-button>
                <el-button type="primary" @click="saveEditedPolicy" class="bg-green-500 text-white hover:bg-green-600 rounded-md">保存</el-button>
            </span>
        </el-dialog>
    </div>
</template>

<script>
    import { ElMessage, ElMessageBox } from 'element-plus'
    import { ref, watch } from 'vue';
    import requestUtil from '@/util/request'
    import { useRouter, useRoute } from 'vue-router'
    import qs from "qs";

    export default {
        setup() {
            const router = useRouter()
            const route = useRoute()
            const policyList = ref([])
            const currentPolicy = ref(null)
            const detailVisible = ref(false)
            const isLoading = ref(false)
            const sortBy = ref('')
            const filterStatus = ref('')
            const searchQuery = ref('')
            const displayedPolicies = ref([])
            const editedPolicy = ref(null)
            const editVisible = ref(false)

            // 获取保单列表
            const fetchPolicies = async () => {
                isLoading.value = true
                try {
                    const currentUser = JSON.parse(sessionStorage.getItem('currentUser'))
                    if (!currentUser?.id) {
                        ElMessage.error('请先登录')
                        return
                    }

                    const res = await requestUtil.get(`user/policy_list/${currentUser.id}`)
                    if (res.data.code == 200) {
                        policyList.value = res.data.data
                        applyFiltersAndSorting()
                    } else {
                        ElMessage.error(res.data.msg || '获取保单列表失败')
                    }
                } catch (error) {
                    ElMessage.error('网络错误')
                    console.error(error)
                } finally {
                    isLoading.value = false
                }
            }

            // 查看保单详情
            const viewPolicyDetail = (policy) => {
                currentPolicy.value = policy
                detailVisible.value = true
            }

            // 退保操作
            const cancelPolicy = (policy) => {
                ElMessageBox.confirm('确定要退保吗？退保后保障将立即终止', '提示', {
                    confirmButtonText: '确定',
                    cancelButtonText: '取消',
                    type: 'warning'
                }).then(async () => {
                    try {
                        let res = await requestUtil.post(`/user/policy_list/cancel/${policy.id}/`)
                        if (res.data.code === 200) {
                            ElMessage.success('退保成功')
                            fetchPolicies() // 刷新列表
                        } else {
                            ElMessage.error(res.msg || '退保失败')
                        }
                    } catch (error) {
                        ElMessage.error('网络错误，请稍后重试')
                        console.error(error)
                    }
                }).catch(() => {})
            }

            // 前往支付页面
            const goToPayment = (policy) => {
                router.push({
                    path: '/payment',
                    query: {
                        policy_number: policy.policy_number,
                        premium: policy.premium,
                        insurance_name: policy.insurance_name
                    }
                })
            }

            // 状态显示转换
            const getStatusText = (status) => {
                const map = {
                    'pending': '待生效',
                    'active': '生效中',
                    'expired': '已过期',
                    'cancelled': '已退保'
                }
                return map[status] || status
            }

            const getStatusType = (status) => {
                const map = {
                    'pending': 'warning',
                    'active': 'success',
                    'expired': 'info',
                    'cancelled': 'danger'
                }
                return map[status] || ''
            }

            // 排序保单
            const sortPolicies = () => {
                applyFiltersAndSorting()
            }

            // 筛选保单
            const filterPolicies = () => {
                applyFiltersAndSorting()
            }

            // 搜索保单
            const searchPolicies = () => {
                applyFiltersAndSorting()
            }

            // 应用筛选和排序
            const applyFiltersAndSorting = () => {
                let filtered = policyList.value
                if (filterStatus.value) {
                    filtered = filtered.filter(policy => policy.status === filterStatus.value)
                }
                if (searchQuery.value) {
                    filtered = filtered.filter(policy => policy.policy_number.includes(searchQuery.value))
                }
                if (sortBy.value === 'policy_number_asc') {
                    filtered.sort((a, b) => a.policy_number.localeCompare(b.policy_number))
                } else if (sortBy.value === 'policy_number_desc') {
                    filtered.sort((a, b) => b.policy_number.localeCompare(a.policy_number))
                } else if (sortBy.value === 'premium_asc') {
                    filtered.sort((a, b) => a.premium - b.premium)
                } else if (sortBy.value === 'premium_desc') {
                    filtered.sort((a, b) => b.premium - a.premium)
                }
                displayedPolicies.value = filtered
            }

            // 编辑保单信息
            const editPolicy = (policy) => {
                editedPolicy.value = {...policy }
                editVisible.value = true
            }

            // 保存编辑后的保单信息
            const saveEditedPolicy = async () => {
                try {
                    const res = await requestUtil.post(`user/policy/update/${editedPolicy.value.id}`, qs.stringify(editedPolicy.value))
                    if (res.data.code === 200) {
                        ElMessage.success('保单信息修改成功')
                        editVisible.value = false
                        fetchPolicies() // 刷新列表
                    } else {
                        ElMessage.error(res.msg || '保单信息修改失败')
                    }
                } catch (error) {
                    ElMessage.error('网络错误，请稍后重试')
                    console.error(error)
                }
            }

            // 续保操作
            const renewPolicy = (policy) => {
                ElMessageBox.confirm('确定要续保该保单吗？', '提示', {
                    confirmButtonText: '确定',
                    cancelButtonText: '取消',
                    type: 'warning'
                }).then(async () => {
                    try {
                        let res = await requestUtil.post(`user/policy/renew/${policy.id}`)
                        if (res.data.code === 200) {
                            // 跳转到支付页面
                            router.push({
                                path: '/payment',
                                query: {
                                    policy_number: policy.policy_number,
                                    premium: policy.premium,
                                    insurance_name: policy.insurance_name
                                }
                            })
                            fetchPolicies() // 刷新列表
                        } else {
                            ElMessage.error(res.msg || '续保失败')
                        }
                    } catch (error) {
                        ElMessage.error('网络错误，请稍后重试')
                        console.error(error)
                    }
                }).catch(() => {})
            }

            watch([sortBy, filterStatus, searchQuery], () => {
                applyFiltersAndSorting()
            })

            watch(() => route.path, () => {
                fetchPolicies()
            })

            return {
                policyList,
                currentPolicy,
                detailVisible,
                isLoading,
                sortBy,
                filterStatus,
                searchQuery,
                displayedPolicies,
                editedPolicy,
                editVisible,
                fetchPolicies,
                viewPolicyDetail,
                cancelPolicy,
                goToPayment,
                getStatusText,
                getStatusType,
                sortPolicies,
                filterPolicies,
                searchPolicies,
                applyFiltersAndSorting,
                editPolicy,
                saveEditedPolicy,
                renewPolicy
            }
        },
        activated() {
            this.fetchPolicies()
        },
        mounted() {
            this.fetchPolicies()
        }
    }
</script>

<style scoped>
    .policy-container {
        padding: 20px;
        background-color: white;
        border-radius: 4px;
        box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);
    }
</style>