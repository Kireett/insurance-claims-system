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
                <el-icon><location /></el-icon>
                <span>保险中心</span>
            </template>
            <el-menu-item index="insurance-list">
                <el-icon><icon-menu /></el-icon>
                <span>保险推荐</span>
            </el-menu-item>
            <el-menu-item index="user-policies">
                <el-icon><icon-menu /></el-icon>
                <span>我的保单</span>
            </el-menu-item>
        </el-sub-menu>
        <el-sub-menu index="2">
            <template #title>
                <el-icon><location /></el-icon>
                <span>理赔中心</span>
            </template>
            <el-menu-item index="claim">
                <el-icon><icon-menu /></el-icon>
                <span>申请理赔</span>
            </el-menu-item>
            <el-menu-item index="user-claim">
                <el-icon><icon-menu /></el-icon>
                <span>理赔进度</span>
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
    import { Location, Menu as IconMenu, User, SwitchButton } from '@element-plus/icons-vue'

    const router = useRouter()
    const emit = defineEmits(['menu-select'])

    const isLoggedIn = computed(() => {
        const currentUser = JSON.parse(sessionStorage.getItem('currentUser'))
        return !!currentUser
    })

    const activeMenu = ref('insurance-list')

    const handleSelect = (index) => {
        activeMenu.value = index
        emit('menu-select', index)
    }

    const goToLogin = () => {
        router.push('/login')
    }

    const handleLogout = () => {
        sessionStorage.removeItem('currentUser')
        window.location.reload() // 刷新页面以更新状态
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