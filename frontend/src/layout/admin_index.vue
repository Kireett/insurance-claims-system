<template>
    <div class="app-wrapper">
        <el-container>
            <el-aside width="200px" class="sidebar-container">
                <AdminMenu @menu-select="handleMenuSelect"/>
            </el-aside>
            <el-container class="main-container">
                <el-main class="content-main">
                    <keep-alive>
                        <component
                                :is="currentTabComponent"
                                :searchQuery="searchQuery"
                                :key="currentTabKey"
                                v-bind="currentComponentProps"
                        />
                    </keep-alive>
                </el-main>
            </el-container>
        </el-container>
    </div>
</template>

<script>
    import AdminMenu from '@/layout/menu/admin_index'
    import UserManagement from '@/views/UserManagement'
    import PolicyManagement from '@/views/PolicyManagement'
    import ClaimManagement from '@/views/ClaimManagement'
    import InsuranceManagement from '@/views/InsuranceManagement'

    export default {
        components: {
            AdminMenu,
            UserManagement,
            PolicyManagement,
            ClaimManagement,
            InsuranceManagement
        },
        data() {
            return {
                searchQuery: '',
                currentTabComponent: 'UserManagement',
                currentTabKey: 'userManagement',
                navigationStack: [],
                currentComponentProps: {}
            };
        },
        methods: {
            handleMenuSelect(index) {
                this.navigationStack = [];
                switch(index) {
                    case 'user-management':
                        this.currentTabComponent = 'UserManagement';
                        this.currentTabKey = 'userManagement';
                        break;
                    case 'insurance-management':
                        this.currentTabComponent = 'InsuranceManagement';
                        this.currentTabKey = 'insuranceManagement';
                        break;
                    case 'policy-management':
                        this.currentTabComponent = 'PolicyManagement';
                        this.currentTabKey = 'policyManagement';
                        break;
                    case 'claim-management':
                        this.currentTabComponent = 'ClaimManagement';
                        this.currentTabKey = 'claimManagement';
                        break;
                    default:
                        this.currentTabComponent = 'UserManagement';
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

</style>