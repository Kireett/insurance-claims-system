<template>
    <div class="claim-container p-6 bg-white rounded-lg shadow-md">
        <!-- 标题部分，调整字体大小 -->
        <h3 class="text-xl font-bold mb-2 text-gray-800 text-center">理赔申请列表</h3>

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
                <el-table-column prop="claim_number" label="理赔编号" width="190" />
                <el-table-column prop="policy_number" label="关联保单号" width="100"  />
                <el-table-column prop="user_name" label="申请人姓名" width="100"  />
                <el-table-column prop="claim_type" label="理赔类型" width="120" />
                <el-table-column prop="incident_date" label="事故日期" width="120" />
                <el-table-column prop="amount_claimed" label="索赔金额(元)" width="120" />
                <el-table-column prop="status" label="状态" width="100">
                    <template #default="{ row }">
                        <el-tag :type="getStatusType(row.status)" class="rounded-full px-3 py-1">
                            {{ getStatusText(row.status) }}
                        </el-tag>
                    </template>
                </el-table-column>
                <el-table-column label="操作" >
                    <template #default="{ row }">
                        <el-button size="small" @click="viewClaimDetail(row)" class="bg-blue-500 text-white hover:bg-blue-600 rounded-md">查看详情</el-button>
                        <el-button
                                size="small"
                                type="success"
                                v-if="row.status === 'submitted'"
                                @click="approveClaim(row)"
                                class="bg-green-500 text-white hover:bg-green-600 rounded-md"
                        >通过</el-button>
                        <el-button
                                size="small"
                                type="danger"
                                v-if="row.status === 'submitted'"
                                @click="rejectClaim(row)"
                                class="bg-red-500 text-white hover:bg-red-600 rounded-md"
                        >拒绝</el-button>
                    </template>
                </el-table-column>
            </el-table>

            <!-- 查询结果为空时的提示 -->
            <el-empty v-if="displayedClaims.length === 0" description="未找到相关理赔申请" class="py-8" />
        </div>

        <!-- 理赔申请详情对话框 -->
        <el-dialog v-model="detailVisible" title="理赔申请详情" width="50%" class="rounded-lg overflow-hidden">
            <template #title>
                <span class="text-lg font-bold text-gray-800">理赔申请详情</span>
            </template>
            <div v-if="currentClaim" class="p-6">
                <el-descriptions border column="2" class="text-gray-700">
                    <el-descriptions-item label="申请人姓名">{{ currentClaim.user_name }}</el-descriptions-item>
                    <el-descriptions-item label="理赔类型">{{ currentClaim.claim_type }}</el-descriptions-item>
                    <el-descriptions-item label="事故日期">{{ currentClaim.incident_date }}</el-descriptions-item>
                    <el-descriptions-item label="事故描述">{{ currentClaim.incident_description }}</el-descriptions-item>
                    <el-descriptions-item label="索赔金额">{{ currentClaim.amount_claimed }}元</el-descriptions-item>
                    <el-descriptions-item label="状态">
                        <el-tag :type="getStatusType(currentClaim.status)" class="rounded-full px-3 py-1">
                            {{ getStatusText(currentClaim.status) }}
                        </el-tag>
                    </el-descriptions-item>
                    <el-descriptions-item label="证明材料">
                        <div class="document-preview">
                            <div v-for="(path, index) in currentClaim.documents" :key="index">
                                <!-- 查看按钮 + 图片预览 -->
                                <el-button
                                        type="primary"
                                        size="small"
                                        @click="toggleImageVisibility(index)"
                                        class="mb-2"
                                >
                                    {{ isImageVisible[index] ? '隐藏图片' : '查看图片' }}
                                </el-button>
                                <!-- 图片容器（默认隐藏，点击按钮后显示） -->
                                <div v-if="isImageVisible[index]" class="image-preview">
                                    <el-image
                                            :src="`http://127.0.0.1:8000/${path}`"
                                            :preview-src-list="[`http://127.0.0.1:8000/${path}`]"
                                            class="w-48 h-48 object-cover rounded-md"
                                    />
                                </div>
                            </div>
                        </div>
                    </el-descriptions-item>
                    <el-descriptions-item label="提交时间">{{ currentClaim.submitted_at }}</el-descriptions-item>
                    <el-descriptions-item label="处理时间">{{ currentClaim.processed_at || '未处理' }}</el-descriptions-item>
                    <el-descriptions-item label="审核意见">{{ currentClaim.reviewer_notes || '无' }}</el-descriptions-item>
                </el-descriptions>
            </div>
            <template #footer>
                <el-button @click="detailVisible = false" class="bg-gray-300 text-gray-700 hover:bg-gray-400 rounded-md">关闭</el-button>
            </template>
        </el-dialog>
    </div>
</template>

<script>
    import { ElMessage, ElMessageBox,ElImageViewer } from 'element-plus'
    import { ref, watch } from 'vue';
    import requestUtil from '@/util/request'
    import { useRouter, useRoute } from 'vue-router'

    export default {

        setup() {
            const router = useRouter()
            const route = useRoute()
            const claimList = ref([])
            const currentClaim = ref(null)
            const detailVisible = ref(false)
            const isLoading = ref(false)
            const sortBy = ref('')
            const filterStatus = ref('')
            const searchQuery = ref('')
            const displayedClaims = ref([])
            // 新增：图片可见性状态（数组，每个元素对应一个文件是否显示）
            const isImageVisible = ref([]);
            // 新增：图片预览对话框状态
            const imageViewerVisible = ref(false);
            // 新增：当前预览的图片 URL 列表
            const currentImageUrls = ref([]);

            // 判断是否为图片文件
            const isImage = (path) => {
                const imageExts = ['jpg', 'jpeg', 'png', 'gif', 'bmp'];
                const ext = path.split('.').pop().toLowerCase();
                return imageExts.includes(ext);
            };

            // 切换图片显示/隐藏
            const toggleImageVisibility = (index) => {
                isImageVisible.value[index] = !isImageVisible.value[index];
            };

            // 打开图片预览对话框（使用 ElImageViewer）
            const openImagePreview = (path) => {
                currentImageUrls.value = [path]; // 设置当前预览的图片 URL
                imageViewerVisible.value = true; // 显示预览对话框
            };


            // 获取理赔申请列表
            const fetchClaims = async () => {
                isLoading.value = true
                try {
                    const res = await requestUtil.get(`user/claim/list`)
                    if (res.data.code == 200) {
                        claimList.value = res.data.data
                        applyFiltersAndSorting()
                    } else {
                        ElMessage.error(res.data.msg || '获取理赔申请列表失败')
                    }
                } catch (error) {
                    ElMessage.error('网络错误')
                    console.error(error)
                } finally {
                    isLoading.value = false
                }
            }

            // 查看理赔申请详情
            const viewClaimDetail = (claim) => {
                currentClaim.value = claim
                detailVisible.value = true
            }

            // 通过理赔申请
            const approveClaim = (claim) => {
                ElMessageBox.confirm('确定要通过该理赔申请吗？', '提示', {
                    confirmButtonText: '确定',
                    cancelButtonText: '取消',
                    type: 'warning'
                }).then(async () => {
                    try {
                        const res = await requestUtil.post(`/user/claim/approve/${claim.id}/`)
                        if (res.data.code === 200) {
                            ElMessage.success('理赔申请通过成功')
                            fetchClaims() // 刷新列表
                        } else {
                            ElMessage.error(res.msg || '理赔申请通过失败')
                        }
                    } catch (error) {
                        ElMessage.error('网络错误，请稍后重试')
                        console.error(error)
                    }
                }).catch(() => {})
            }

            // 拒绝理赔申请
            const rejectClaim = (claim) => {
                ElMessageBox.confirm('确定要拒绝该理赔申请吗？', '提示', {
                    confirmButtonText: '确定',
                    cancelButtonText: '取消',
                    type: 'warning'
                }).then(async () => {
                    try {
                        const res = await requestUtil.post(`/user/claim/reject/${claim.id}/`)
                        if (res.code === 200) {
                            ElMessage.success('理赔申请拒绝成功')
                            fetchClaims() // 刷新列表
                        } else {
                            ElMessage.error(res.msg || '理赔申请拒绝失败')
                        }
                    } catch (error) {
                        ElMessage.error('网络错误，请稍后重试')
                        console.error(error)
                    }
                }).catch(() => {})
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

            // 排序理赔申请
            const sortClaims = () => {
                applyFiltersAndSorting()
            }

            // 筛选理赔申请
            const filterClaims = () => {
                applyFiltersAndSorting()
            }

            // 搜索理赔申请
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
                if (sortBy.value === 'claim_number_asc') {
                    filtered.sort((a, b) => a.claim_number.localeCompare(b.claim_number))
                } else if (sortBy.value === 'claim_number_desc') {
                    filtered.sort((a, b) => b.claim_number.localeCompare(a.claim_number))
                } else if (sortBy.value === 'amount_claimed_asc') {
                    filtered.sort((a, b) => a.amount_claimed - b.amount_claimed)
                } else if (sortBy.value === 'amount_claimed_desc') {
                    filtered.sort((a, b) => b.amount_claimed - a.amount_claimed)
                }
                displayedClaims.value = filtered
            }

            watch([sortBy, filterStatus, searchQuery], () => {
                applyFiltersAndSorting()
            })

            watch(() => route.path, () => {
                fetchClaims()
            })

            // 在查看详情时初始化图片可见性状态
            watch(currentClaim, (newVal) => {
                if (newVal) {
                    // 初始化所有图片为隐藏状态
                    isImageVisible.value = newVal.documents.map(() => false);
                }
            });

            return {
                claimList,
                currentClaim,
                detailVisible,
                isLoading,
                sortBy,
                filterStatus,
                searchQuery,
                displayedClaims,
                isImageVisible,
                imageViewerVisible,
                currentImageUrls,
                toggleImageVisibility,
                isImage,
                openImagePreview,
                fetchClaims,
                viewClaimDetail,
                approveClaim,
                rejectClaim,
                getStatusText,
                getStatusType,
                sortClaims,
                filterClaims,
                searchClaims,
                applyFiltersAndSorting
            }
        },
        activated() {
            this.fetchClaims()
        },
        mounted() {
            this.fetchClaims()
        }
    }
</script>

<style scoped>
    .claim-container {
        padding: 20px;
        background-color: white;
        border-radius: 4px;
        box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);
    }
</style>