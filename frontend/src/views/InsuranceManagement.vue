<template>
    <div class="insurance-management-container">
        <!-- 搜索和操作区域 -->
        <div class="search-operation fixed top-0 left-0 right-0 bg-white p-4 shadow-md z-10">
            <el-row :gutter="16">
                <el-col :span="8">
                    <el-input v-model="searchQuery" placeholder="搜索保险名称或描述" clearable @clear="filterInsurances">
                        <template #append>
                            <el-button @click="filterInsurances" icon="el-icon-search"></el-button>
                        </template>
                    </el-input>
                </el-col>
                <el-col :span="8">
                    <el-select v-model="selectedCategory" placeholder="选择保险分类" @change="filterInsurances" clearable>
                        <el-option label="全部" value=""></el-option>
                        <el-option v-for="category in uniqueCategories" :key="category" :label="category" :value="category"></el-option>
                    </el-select>
                </el-col>
                <el-col :span="8" class="text-right">
                    <el-button type="primary" @click="openAddDialog" icon="el-icon-plus">新增保险</el-button>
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
                    :class="{'disabled-insurance': insurance.status === 0}"
            >
                <!-- 保险公司和状态 -->
                <el-descriptions-item label="保险公司">
                    <el-tag type="info">{{ insurance.company }}</el-tag>
                    <el-tag :type="insurance.status === 1 ? 'success' : 'danger'" style="margin-left: 10px">
                        {{ insurance.status === 1 ? '上架' : '下架' }}
                    </el-tag>
                </el-descriptions-item>

                <!-- 保险分类 -->
                <el-descriptions-item label="分类">{{ insurance.category }}</el-descriptions-item>

                <!-- 保险描述（简版） -->
                <el-descriptions-item label="保障内容" :span="2">
                    {{ insurance.description.substring(0, 50) }}...
                    <el-popover placement="right" width="400" trigger="hover">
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

                <!-- 管理操作按钮 -->
                <el-descriptions-item label="操作">
                    <el-button-group>
                        <el-button
                                type="primary"
                                size="small"
                                @click="openEditDialog(insurance)"
                                icon="el-icon-edit">
                            编辑
                        </el-button>
                        <el-button
                                :type="insurance.status === 1 ? 'warning' : 'success'"
                                size="small"
                                @click="toggleStatus(insurance)"
                                :icon="insurance.status === 1 ? 'el-icon-bottom' : 'el-icon-top'">
                            {{ insurance.status === 1 ? '下架' : '上架' }}
                        </el-button>
                        <el-popconfirm
                                title="确定删除该保险吗？"
                                @confirm="deleteInsurance(insurance.id)"
                        >
                            <el-button
                                    slot="reference"
                                    type="danger"
                                    size="small"
                                    icon="el-icon-delete">
                                删除
                            </el-button>
                        </el-popconfirm>
                    </el-button-group>
                    <el-popover
                            placement="top"
                            width="200"
                            trigger="hover">
                        <div style="line-height: 1.6">
                            <p><strong>保单号前缀：</strong>{{ insurance.policy_number_prefix }}</p>
                            <p><strong>适用地区：</strong>{{ insurance.region }}</p>
                            <p><strong>创建时间：</strong>{{ formatDate(insurance.created_at) }}</p>
                        </div>
                        <el-button slot="reference" type="text" size="mini">更多信息</el-button>
                    </el-popover>
                </el-descriptions-item>
            </el-descriptions>

            <!-- 分页 -->
            <div class="pagination-container">
                <el-pagination
                        @size-change="handleSizeChange"
                        @current-change="handleCurrentChange"
                        :current-page="currentPage"
                        :page-sizes="[10, 20, 50, 100]"
                        :page-size="pageSize"
                        layout="total, sizes, prev, pager, next, jumper"
                        :total="total"
                ></el-pagination>
            </div>

            <!-- 查询结果为空时的提示 -->
            <el-empty v-if="filteredInsurances.length === 0" description="未找到相关保险" />
        </div>

        <!-- 新增/编辑保险对话框 -->
        <el-dialog
                :title="dialogTitle"
                v-model="dialogVisible"
                width="50%"
                @close="resetForm"
        >
            <el-form :model="insuranceForm" :rules="insuranceRules" ref="insuranceForm" label-width="120px">
                <el-tabs v-model="activeTab">
                    <el-tab-pane label="基本信息" name="basic">
                        <el-row :gutter="20">
                            <el-col :span="12">
                                <el-form-item label="保险名称" prop="name">
                                    <el-input v-model="insuranceForm.name"></el-input>
                                </el-form-item>
                                <el-form-item label="保险公司" prop="company">
                                    <el-input v-model="insuranceForm.company"></el-input>
                                </el-form-item>
                                <el-form-item label="保险分类" prop="category">
                                    <el-select v-model="insuranceForm.category" placeholder="请选择分类">
                                        <el-option
                                                v-for="category in uniqueCategories"
                                                :key="category"
                                                :label="category"
                                                :value="category"
                                        ></el-option>
                                    </el-select>
                                </el-form-item>
                                <el-form-item label="价格(元)" prop="price">
                                    <el-input-number v-model="insuranceForm.price" :min="0" :precision="2"></el-input-number>
                                </el-form-item>
                                <el-form-item label="保费类型" prop="premium_type">
                                    <el-input v-model="insuranceForm.premium_type" placeholder="如：年缴、月缴"></el-input>
                                </el-form-item>
                            </el-col>
                            <el-col :span="12">
                                <el-form-item label="保险期限(天)" prop="duration">
                                    <el-input-number v-model="insuranceForm.duration" :min="1"></el-input-number>
                                </el-form-item>
                                <el-form-item label="最小年龄" prop="min_age">
                                    <el-input-number v-model="insuranceForm.min_age" :min="0" :max="insuranceForm.max_age"></el-input-number>
                                </el-form-item>
                                <el-form-item label="最大年龄" prop="max_age">
                                    <el-input-number v-model="insuranceForm.max_age" :min="insuranceForm.min_age"></el-input-number>
                                </el-form-item>
                                <el-form-item label="适用地区" prop="region">
                                    <el-input v-model="insuranceForm.region"></el-input>
                                </el-form-item>
                                <el-form-item label="保单号前缀" prop="policy_number_prefix">
                                    <el-input v-model="insuranceForm.policy_number_prefix"></el-input>
                                </el-form-item>
                            </el-col>
                        </el-row>
                        <el-form-item label="保险描述" prop="description">
                            <el-input
                                    type="textarea"
                                    v-model="insuranceForm.description"
                                    :rows="3"
                                    placeholder="请输入保险的详细描述"
                            ></el-input>
                        </el-form-item>
                        <el-form-item label="特别福利" prop="benefits">
                            <el-input
                                    type="textarea"
                                    v-model="insuranceForm.benefits"
                                    :rows="2"
                                    placeholder="请输入保险的特别福利"
                            ></el-input>
                        </el-form-item>
                    </el-tab-pane>
                    <el-tab-pane label="理赔信息" name="claim">
                        <el-row :gutter="20">
                            <el-col :span="12">
                                <el-form-item label="理赔成功率(%)" prop="claim_settlement_rate">
                                    <el-input-number
                                            v-model="insuranceForm.claim_settlement_rate"
                                            :min="0"
                                            :max="100"
                                            :precision="2"
                                    ></el-input-number>
                                </el-form-item>
                                <el-form-item label="平均理赔时间(天)" prop="average_processing_time">
                                    <el-input-number
                                            v-model="insuranceForm.average_processing_time"
                                            :min="1"
                                    ></el-input-number>
                                </el-form-item>
                            </el-col>
                            <el-col :span="12">
                                <el-form-item label="用户评分" prop="rating">
                                    <el-rate
                                            v-model="insuranceForm.rating"
                                            show-score
                                            :max="10"
                                            text-color="#ff9900"
                                    ></el-rate>
                                </el-form-item>
                                <el-form-item label="状态" prop="status">
                                    <el-switch
                                            v-model="insuranceForm.status"
                                            active-value="1"
                                            inactive-value="0"
                                            active-text="上架"
                                            inactive-text="下架"
                                    ></el-switch>
                                </el-form-item>
                            </el-col>
                        </el-row>
                    </el-tab-pane>
                </el-tabs>
            </el-form>
            <span slot="footer" class="dialog-footer">
                <el-button @click="dialogVisible = false">取消</el-button>
                <el-button type="primary" @click="submitForm">提交</el-button>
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
                loading: false,
                searchQuery: '',
                selectedCategory: '',
                uniqueCategories: [],
                currentPage: 1,
                pageSize: 10,
                total: 0,
                dialogVisible: false,
                dialogTitle: '新增保险',
                activeTab: 'basic',
                insuranceForm: {
                    id: null,
                    name: '',
                    company: '',
                    category: '',
                    description: '',
                    benefits: '',
                    price: 0,
                    premium_type: '',
                    duration: 365,
                    min_age: 0,
                    max_age: 100,
                    region: '全国',
                    policy_number_prefix: '',
                    claim_settlement_rate: 95,
                    average_processing_time: 7,
                    rating: 8,
                    status: '1'
                },
                insuranceRules: {
                    name: [{ required: true, message: '请输入保险名称', trigger: 'blur' }],
                    company: [{ required: true, message: '请输入保险公司', trigger: 'blur' }],
                    category: [{ required: true, message: '请选择保险分类', trigger: 'change' }],
                    price: [{ required: true, message: '请输入价格', trigger: 'blur' }],
                    duration: [{ required: true, message: '请输入保险期限', trigger: 'blur' }],
                    claim_settlement_rate: [{ required: true, message: '请输入理赔成功率', trigger: 'blur' }],
                    description: [{ required: true, message: '请输入保险描述', trigger: 'blur' }]
                }
            }
        },
        created() {
            this.loading = true
            const storedInsurances = window.sessionStorage.getItem("insurance");
            if (storedInsurances) {
                this.insurances = JSON.parse(storedInsurances);
                this.filteredInsurances = this.insurances;
                this.getUniqueCategories();
            }
        },
        methods: {

            getUniqueCategories() {
                const categories = this.insurances.map(insurance => insurance.category)
                this.uniqueCategories = [...new Set(categories)]
            },
            filterInsurances() {
                this.filteredInsurances = this.insurances.filter(insurance => {
                    const nameMatch = insurance.name.includes(this.searchQuery)
                    const descriptionMatch = insurance.description.includes(this.searchQuery)
                    const categoryMatch = this.selectedCategory === '' || insurance.category === this.selectedCategory

                    return (nameMatch || descriptionMatch) && categoryMatch
                })
            },
            handleSizeChange(val) {
                this.pageSize = val
                this.loadInsurances()
            },
            handleCurrentChange(val) {
                this.currentPage = val
                this.loadInsurances()
            },
            openAddDialog() {
                this.dialogTitle = '新增保险'
                this.dialogVisible = true
            },
            openEditDialog(row) {
                this.dialogTitle = '编辑保险'
                this.insuranceForm = JSON.parse(JSON.stringify(row))
                this.dialogVisible = true
            },
            async submitForm() {
                this.$refs.insuranceForm.validate(async (valid) => {
                    if (valid) {
                        try {
                            let result
                            if (this.insuranceForm.id) {
                                // 编辑
                                result = await requestUtil.post(
                                    "admin/insurance/update",
                                    qs.stringify(this.insuranceForm)
                                )
                            } else {
                                // 新增
                                result = await requestUtil.post(
                                    "admin/insurance/add",
                                    qs.stringify(this.insuranceForm))
                            }

                            if (result.data.code === 200) {
                                this.$message.success(this.insuranceForm.id ? '更新成功' : '新增成功')
                                this.dialogVisible = false
                                this.loadInsurances()
                            } else {
                                this.$message.error(result.data.info || '操作失败')
                            }
                        } catch (error) {
                            console.error(error)
                            this.$message.error('操作失败')
                        }
                    } else {
                        return false
                    }
                })
            },
            async toggleStatus(insurance) {
                try {
                    const newStatus = insurance.status === 1 ? 0 : 1
                    const result = await requestUtil.post(
                        "admin/insurance/update_status",
                        qs.stringify({ id: insurance.id, status: newStatus })
                    )

                    if (result.data.code === 200) {
                        this.$message.success('状态更新成功')
                        insurance.status = newStatus
                    } else {
                        this.$message.error(result.data.info || '状态更新失败')
                    }
                } catch (error) {
                    console.error(error)
                    this.$message.error('状态更新失败')
                }
            },
            async deleteInsurance(id) {
                try {
                    const result = await requestUtil.post(
                        "admin/insurance/delete",
                        qs.stringify({ id })
                    )

                    if (result.data.code === 200) {
                        this.$message.success('删除成功')
                        this.loadInsurances()
                    } else {
                        this.$message.error(result.data.info || '删除失败')
                    }
                } catch (error) {
                    console.error(error)
                    this.$message.error('删除失败')
                }
            },
            resetForm() {
                this.$refs.insuranceForm.resetFields()
                this.insuranceForm = {
                    id: null,
                    name: '',
                    company: '',
                    category: '',
                    description: '',
                    benefits: '',
                    price: 0,
                    premium_type: '',
                    duration: 365,
                    min_age: 0,
                    max_age: 100,
                    region: '全国',
                    policy_number_prefix: '',
                    claim_settlement_rate: 95,
                    average_processing_time: 7,
                    rating: 8,
                    status: '1'
                }
                this.activeTab = 'basic'
            },
            formatDate(dateStr) {
                if (!dateStr) return ''
                const date = new Date(dateStr)
                return `${date.getFullYear()}-${(date.getMonth() + 1).toString().padStart(2, '0')}-${date.getDate().toString().padStart(2, '0')} ${date.getHours().toString().padStart(2, '0')}:${date.getMinutes().toString().padStart(2, '0')}`
            }
        }
    }
</script>

<style scoped>
    .mt-20 {
        margin-top: 5rem;
    }

    .pagination-container {
        margin-top: 20px;
        text-align: right;
    }

    .text-right {
        text-align: right;
    }

    .el-form-item {
        margin-bottom: 18px;
    }

    .el-tabs {
        margin-top: -20px;
    }

    .disabled-insurance {
        opacity: 0.7;
        background-color: #f5f5f5;
    }

    .el-button-group {
        margin-right: 10px;
    }
</style>