<template>
    <div class="app-wrapper">
        <el-container>
            <el-aside width="200px" class="sidebar-container">
                <Menu @menu-select="handleMenuSelect"/>
            </el-aside>
            <el-container class="main-container">
                <el-main class="content-main">
                    <keep-alive>
                        <component
                                :is="currentTabComponent"
                                :searchQuery="searchQuery"
                                :key="currentTabKey"
                                @navigate-to-payment="handlePaymentNavigation"
                                @payment-completed="handlePaymentCompleted"
                                @navigate-to-claim="handleClaimNavigation"
                                v-bind="currentComponentProps"
                        />
                    </keep-alive>
                </el-main>
            </el-container>
        </el-container>
    </div>
</template>

<script>
    import Menu from '@/layout/menu/index'
    import Footer from '@/layout/footer'
    import InsuranceList from '@/views/InsuranceList'
    import UserPolicies from '@/views/UserPolicies'
    import Payment from '@/views/Payment'
    import Claim from '@/views/Claim'
    import UserClaim from '@/views/UserClaim'

    export default {
        components: {
            Menu,
            Footer,
            InsuranceList,
            UserPolicies,
            Payment,
            Claim,
            UserClaim
        },
        data() {
            return {
                searchQuery: '',
                currentTabComponent: 'InsuranceList',
                currentTabKey: 'insurance',
                navigationStack: [],
                currentComponentProps: {}
            };
        },
        methods: {
            handleMenuSelect(index) {
                this.navigationStack = [];
                switch(index) {
                    case 'insurance-list':
                        this.currentTabComponent = 'InsuranceList';
                        this.currentTabKey = 'insurance';
                        break;
                    case 'user-policies':
                        this.currentTabComponent = 'UserPolicies';
                        this.currentTabKey = 'policies';
                        break;
                    case 'claim':
                        this.currentTabComponent = 'Claim';
                        this.currentTabKey = 'claim';
                        break;
                    case 'user-claim':
                        this.currentTabComponent = 'UserClaim';
                        this.currentTabKey = 'userclaim';
                        break;
                    default:
                        this.currentTabComponent = 'InsuranceList';
                }
            },
            handlePaymentNavigation(policyData) {
                this.navigationStack.push({
                    component: this.currentTabComponent,
                    key: this.currentTabKey
                });

                this.currentTabComponent = 'Payment';
                this.currentTabKey = `payment-${Date.now()}`;
                this.currentComponentProps = {
                    policy_number: policyData.policy_number,
                    premium: policyData.premium
                };
            },
            handleClaimNavigation(policyData) {
                this.navigationStack.push({
                    component: this.currentTabComponent,
                    key: this.currentTabKey
                });

                this.currentTabComponent = 'Claim';
                this.currentTabKey = `claim-${Date.now()}`;
                this.currentComponentProps = {
                    policyNumber: policyData.policy_number
                };
            },
            handlePaymentCompleted() {
                if (this.navigationStack.length > 0) {
                    const prevState = this.navigationStack.pop();
                    this.currentTabComponent = prevState.component;
                    this.currentTabKey = `${prevState.key}-${Date.now()}`;
                    this.currentComponentProps = {};
                } else {
                    this.currentTabComponent = 'UserPolicies';
                    this.currentTabKey = `policies-${Date.now()}`;
                    this.currentComponentProps = {};
                }
            }
        }
    };
</script>

<style scoped>
    /* 原有样式保持不变 */
    .app-wrapper {
        position: relative;
        width: 100%;
        height: 100%;
    }

    .sidebar-container {
        background-color: #2d3a4b;
        height: 100vh;
    }

    .el-container {
        height: 100vh;
    }

    .el-header {
        padding-left: 0px;
        padding-right: 0px;
    }

    :deep(ul.el-menu) {
        border-right-width: 0px;
    }

    /*.el-main {*/
    /*    !*padding: 20px;*!*/
    /*    background-color: #f0f2f5;*/
    /*}*/
</style>