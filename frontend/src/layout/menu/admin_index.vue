<template>
    <el-menu
            active-text-color="#ffd04b"
            background-color="#2d3a4b"
            class="el-menu-vertical-demo"
            text-color="#fff"
            @select="handleSelect"
            :default-active="activeMenu"
    >
        <el-sub-menu index="1">
            <template #title>
                <el-icon><User /></el-icon>
                <span>用户管理</span>
            </template>
            <el-menu-item index="user-management">
                <el-icon><IconMenu /></el-icon>
                <span>用户列表</span>
            </el-menu-item>
        </el-sub-menu>
        <el-sub-menu index="2">
            <template #title>
                <el-icon><Document /></el-icon>
                <span>业务处理</span>
            </template>
            <el-menu-item index="insurance-management">
                <el-icon><IconMenu /></el-icon>
                <span>保险列表</span>
            </el-menu-item>
            <el-menu-item index="policy-management">
                <el-icon><IconMenu /></el-icon>
                <span>保单列表</span>
            </el-menu-item>
            <el-menu-item index="claim-management">
                <el-icon><IconMenu /></el-icon>
                <span>理赔审批</span>
            </el-menu-item>
        </el-sub-menu>

        <!-- 登录/退出按钮 -->
        <el-menu-item
                v-if="!isLoggedIn"
                index="login"
                @click="goToLogin"
        >
            <el-icon><user /></el-icon>
            <span>登录</span>
        </el-menu-item>
        <el-menu-item
                v-else
                index="logout"
                @click="handleLogout"
        >
            <el-icon><switch-button /></el-icon>
            <span>退出登录</span>
        </el-menu-item>
    </el-menu>
</template>

<script setup>
    import { ref, computed } from 'vue'
    import { useRouter } from 'vue-router'
    import { User, Document, FileSearch, Menu as IconMenu, SwitchButton } from '@element-plus/icons-vue'

    const router = useRouter()
    const emit = defineEmits(['menu-select'])

    const isLoggedIn = computed(() => {
        const currentUser = JSON.parse(sessionStorage.getItem('currentUser'))
        return !!currentUser
    })

    const activeMenu = ref('user-management')

    const handleSelect = (index) => {
        activeMenu.value = index
        emit('menu-select', index)
    }

    const handleLogout = () => {
        sessionStorage.removeItem('currentUser')
        window.location.reload() // 刷新页面以更新状态
    }

    const goToLogin = () => {
        router.push('/login')
    }
</script>

<style lang="scss" scoped>
    .el-menu {
        height: 100vh;
        display: flex;
        flex-direction: column;

        .el-menu-item:last-child {
            margin-top: auto;
        }
    }
</style>