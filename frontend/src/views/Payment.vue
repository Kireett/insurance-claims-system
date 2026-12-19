<template>
    <div class="payment-container">
        <h2>支付保费</h2>
        <el-form :model="paymentForm" label-width="120px">
            <el-form-item label="保单号">
                <el-input v-model="paymentForm.policy_number" disabled></el-input>
            </el-form-item>
            <el-form-item label="保险名称">
                <el-input v-model="paymentForm.insurance_name" disabled></el-input>
            </el-form-item>
            <el-form-item label="支付金额">
                <el-input v-model="paymentForm.premium" disabled>
                    <template #append>元</template>
                </el-input>
            </el-form-item>
            <el-form-item label="银行卡号" required>
                <el-input
                        v-model="paymentForm.card_number"
                        placeholder="请输入16位银行卡号"
                        maxlength="16"
                        show-word-limit
                ></el-input>
            </el-form-item>
            <el-form-item label="有效期" required>
                <el-input
                        v-model="paymentForm.expiry_date"
                        placeholder="MM/YY"
                        maxlength="5"
                ></el-input>
            </el-form-item>
            <el-form-item label="CVV" required>
                <el-input
                        v-model="paymentForm.cvv"
                        placeholder="卡片背面3位数字"
                        maxlength="3"
                        show-password
                ></el-input>
            </el-form-item>
        </el-form>
        <div class="payment-actions">
            <el-button type="primary" @click="submitPayment">立即支付</el-button>
            <el-button @click="handleCancel">取消订单</el-button>
            <el-button @click="handleTemporaryLeave">暂时离开</el-button>
        </div>
    </div>
</template>

<script>
    import requestUtil from '@/util/request'
    import qs from 'qs'
    import {ElMessage} from "element-plus";

    export default {
        data() {
            return {
                paymentForm: {
                    policy_number: '',
                    insurance_name: '',
                    premium: 0,
                    card_number: '',
                    expiry_date: '',
                    cvv: ''
                }
            }
        },
        created() {
            // 统一从路由query获取数据
            const query = this.$route.query;
            if (query.policy_number && query.premium) {
                this.paymentForm.policy_number = query.policy_number;
                this.paymentForm.premium = query.premium;
                this.paymentForm.insurance_name = query.insurance_name;
            } else {
                this.$message.error('保单信息缺失');
                this.$router.back(); // 返回上一页
            }
        },
        methods: {
            async submitPayment() {
                if (!this.validateForm()) return;

                try {
                    const result = await requestUtil.post(
                        "user/payment/create",
                        qs.stringify(this.paymentForm)
                    )

                    if (result.data.code === 200) {
                        this.$message.success('支付成功！')
                        this.$emit('payment-completed');
                        this.$router.back();
                    } else {
                        this.$message.error(result.data.info || '支付失败，请重试')
                    }
                } catch (error) {
                    this.$message.error('支付请求失败，请稍后再试')
                    console.error('支付错误:', error)
                }
            },

            async handleCancel() {
                try {
                    const res = await requestUtil.del(`user/payment/cancel/${this.paymentForm.policy_number}`)
                    if (res.data.code == 200) {
                        this.$message.success('取消订单成功！')
                        this.$router.back();
                    } else {
                        ElMessage.error(res.data.msg || '取消订单失败')
                    }
                } catch (error) {
                    ElMessage.error('网络错误')
                    console.error(error)
                }
            },

            handleTemporaryLeave() {
                // 这里可以添加暂时离开的逻辑，例如保存表单数据到本地存储等
                this.$message.info('你已暂时离开支付页面，数据已保存。')
                this.$router.back();
            },

            validateForm() {
                if (!this.paymentForm.card_number || !/^\d{16}$/.test(this.paymentForm.card_number)) {
                    this.$message.error('请输入有效的16位银行卡号')
                    return false
                }

                if (!this.paymentForm.expiry_date || !/^\d{2}\/\d{2}$/.test(this.paymentForm.expiry_date)) {
                    this.$message.error('请输入有效的有效期格式(MM/YY)')
                    return false
                }

                if (!this.paymentForm.cvv || !/^\d{3}$/.test(this.paymentForm.cvv)) {
                    this.$message.error('请输入有效的3位CVV码')
                    return false
                }

                return true
            }
        }
    }
</script>

<style scoped>
    .payment-container {
        padding: 20px;
        background: #fff;
        border-radius: 4px;
        max-width: 800px;
        margin: 0 auto;
    }

    .payment-actions {
        margin-top: 30px;
        text-align: center;
    }

    .el-form-item {
        margin-bottom: 22px;
    }

    .el-input {
        width: 100%;
        max-width: 300px;
    }
</style>
