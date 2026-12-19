<template>
    <div class="claim-container p-6 bg-white rounded-lg shadow-md">
        <!-- 标题部分，调整字体大小 -->
        <h3 class="text-xl font-bold mb-2 text-gray-800 text-center">我的理赔列表</h3>

        <!-- 排序和筛选区域，调整大小和间隙 -->
        <div class="flex justify-center mb-4 space-x-6">
            <el-input v-model="searchQuery" placeholder="搜索理赔编号" clearable @keyup.enter="searchClaims" class="w-48">
                <template #prefix>
                    <i class="fa-solid fa-magnifying-glass text-gray-400"></i>
                </template>
            </el-input>
            <div class="flex space-x-6">
                <el-select v-model="filterStatus" placeholder="筛选状态" @change="filterClaims" class="w-48">
                    <el-option label="全部" value=""></el-option>
                    <el-option label="已提交" value="submitted"></el-option>
                    <el-option label="审核中" value="under_review"></el-option>
                    <el-option label="已通过" value="approved"></el-option>
                    <el-option label="已拒绝" value="rejected"></el-option>
                    <el-option label="已赔付" value="paid"></el-option>
                </el-select>
            </div>
        </div>

        <!-- 数据加载状态提示 -->
        <div v-if="isLoading" class="text-center text-gray-500 py-8">
            <i class="fa-solid fa-spinner fa-spin"></i> 加载中...
        </div>
        <div v-else>
            <el-table :data="displayedClaims" style="width: 100%" border stripe class="rounded-lg overflow-hidden">
                <el-table-column prop="claim_number" label="理赔编号" />
                <el-table-column prop="claim_type" label="理赔类型" width="120"  />
                <el-table-column prop="policy_number" label="保单号" width="120"  />
                <el-table-column prop="incident_date" label="事故日期" width="120" />
                <el-table-column prop="amount_claimed" label="索赔金额(元)" width="120" />
                <el-table-column prop="status" label="状态" width="100">
                    <template #default="{ row }">
                        <el-tag :type="getStatusType(row.status)" class="rounded-full px-3 py-1">
                            {{ getStatusText(row.status) }}
                        </el-tag>
                    </template>
                </el-table-column>
                <el-table-column label="操作" width="180">
                    <template #default="{ row }">
                        <el-button size="small" @click="viewClaimDetail(row)" class="bg-blue-500 text-white hover:bg-blue-600 rounded-md">查看详情</el-button>
                        <el-button size="small" @click="cancelClaim(row)" class="bg-red-500 text-white hover:bg-red-600 rounded-md ml-2" :disabled="row.status!== 'submitted'">取消理赔</el-button>
                    </template>
                </el-table-column>
            </el-table>

            <!-- 查询结果为空时的提示 -->
            <el-empty v-if="displayedClaims.length === 0" description="未找到相关理赔记录" class="py-8" />
        </div>

        <!-- 理赔详情对话框 -->
        <el-dialog v-model="detailVisible" title="理赔详情" width="50%" class="rounded-lg overflow-hidden">
            <template #title>
                <span class="text-lg font-bold text-gray-800">理赔详情</span>
            </template>
            <div v-if="currentClaim" class="p-6">
                <el-descriptions border column="2" class="text-gray-700">
                    <el-descriptions-item label="理赔编号">{{ currentClaim.claim_number }}</el-descriptions-item>
                    <el-descriptions-item label="关联保单">{{ currentClaim.policy_number || '无' }}</el-descriptions-item>
                    <el-descriptions-item label="申请人">{{ currentClaim.username || '无' }}</el-descriptions-item>
                    <el-descriptions-item label="理赔类型">{{ currentClaim.claim_type }}</el-descriptions-item>
                    <el-descriptions-item label="事故日期">{{ currentClaim.incident_date }}</el-descriptions-item>
                    <el-descriptions-item label="事故描述">{{ currentClaim.incident_description }}</el-descriptions-item>
                    <el-descriptions-item label="索赔金额">{{ currentClaim.amount_claimed }}元</el-descriptions-item>
                    <el-descriptions-item label="状态">
                        <el-tag :type="getStatusType(currentClaim.status)" class="rounded-full px-3 py-1">
                            {{ getStatusText(currentClaim.status) }}
                        </el-tag>
                    </el-descriptions-item>
                    <el-descriptions-item label="提交时间">{{ currentClaim.submitted_at }}</el-descriptions-item>
                    <el-descriptions-item label="处理时间">{{ currentClaim.processed_at || '未处理' }}</el-descriptions-item>
                    <el-descriptions-item label="审核意见">{{ currentClaim.reviewer_notes || '无' }}</el-descriptions-item>
                    <el-descriptions-item label="证明材料">
                        <div class="document-preview">
                            <div v-for="(path, index) in currentClaim.documents" :key="index">
                                <!-- 图片预览按钮 -->
                                <el-button
                                        v-if="isImage(path)"
                                        size="small"
                                        type="primary"
                                        @click="openImagePreview(`http://127.0.0.1:8000/${path}`)"
                                        class="mb-2 mr-2"
                                >
                                    查看图片
                                </el-button>
                                <!-- 非图片文件显示路径 -->
                                <span v-else>{{ path }}</span>
                            </div>
                        </div>
                    </el-descriptions-item>
                </el-descriptions>
            </div>
            <template #footer>
                <el-button @click="detailVisible = false" class="bg-gray-300 text-gray-700 hover:bg-gray-400 rounded-md">关闭</el-button>
            </template>
        </el-dialog>
    </div>
</template>

<script setup>
    import { ElMessage } from 'element-plus'
    import { ref, onMounted, watch } from 'vue';
    import requestUtil from '@/util/request'

    const claimList = ref([])
    const currentClaim = ref(null)
    const detailVisible = ref(false)
    const isLoading = ref(false)
    const filterStatus = ref('')
    const searchQuery = ref('')
    const displayedClaims = ref([])

    // 获取理赔列表
    const fetchClaims = async () => {
        isLoading.value = true
        try {
            const currentUserStr = sessionStorage.getItem('currentUser')
            if (!currentUserStr) {
                ElMessage.error('请先登录')
                return
            }
            const currentUser = JSON.parse(currentUserStr)
            const res = await requestUtil.get(`user/claim_list/${currentUser.id}`)
            if (res.data.code == 200) {
                claimList.value = res.data.data
                applyFiltersAndSorting()
            } else {
                ElMessage.error(res.data.msg || '获取理赔列表失败')
            }
        } catch (error) {
            ElMessage.error('网络错误')
            console.error(error)
        } finally {
            isLoading.value = false
        }
    }

    // 查看理赔详情
    const viewClaimDetail = (claim) => {
        currentClaim.value = claim
        detailVisible.value = true
    }

    // 状态显示转换
    const getStatusText = (status) => {
        const map = {
            'submitted': '已提交',
            'under_review': '审核中',
            'approved': '已通过',
            'rejected': '已拒绝',
            'paid': '已赔付'
        }
        return map[status] || status
    }

    const getStatusType = (status) => {
        const map = {
            'submitted': 'info',
            'under_review': 'warning',
            'approved': 'success',
            'rejected': 'danger',
            'paid': 'success'
        }
        return map[status] || ''
    }

    // 筛选理赔
    const filterClaims = () => {
        applyFiltersAndSorting()
    }

    // 搜索理赔
    const searchClaims = () => {
        applyFiltersAndSorting()
    }

    // 应用筛选和排序
    const applyFiltersAndSorting = () => {
        let filtered = claimList.value
        if (filterStatus.value) {
            filtered = filtered.filter(claim => claim.status === filterStatus.value)
        }
        if (searchQuery.value) {
            filtered = filtered.filter(claim => claim.claim_number.includes(searchQuery.value))
        }
        displayedClaims.value = filtered
    }

    // 取消理赔
    const cancelClaim = async (claim) => {
        try {
            const res = await requestUtil.post(`user/cancel_claim/${claim.id}/`)
            if (res.data.code == 200) {
                ElMessage.success('理赔取消成功')
                fetchClaims()
            } else {
                ElMessage.error(res.data.msg || '取消理赔失败')
            }
        } catch (error) {
            ElMessage.error('网络错误')
            console.error(error)
        }
    }

    // 判断是否为图片文件
    const isImage = (path) => {
        const imageExtensions = ['.jpg', '.jpeg', '.png', '.gif', '.bmp'];
        const ext = path.slice(path.lastIndexOf('.')).toLowerCase();
        return imageExtensions.includes(ext);
    }

    // 打开图片预览（这里只是占位，需要根据实际情况实现）
    const openImagePreview = (path) => {
        console.log('Opening image preview:', path);
    }

    watch([filterStatus, searchQuery], () => {
        applyFiltersAndSorting()
    })

    onMounted(() => {
        fetchClaims()
    })
</script>

<style scoped>
    .claim-container {
        padding: 20px;
        background-color: white;
        border-radius: 4px;
        box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);
    }
</style>