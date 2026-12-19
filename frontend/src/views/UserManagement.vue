<template>
    <div>
        <!-- 搜索框 -->
        <el-input
                v-model="searchQuery"
                placeholder="搜索用户"
                @keyup.enter="searchUsers"
        ></el-input>
        <el-button @click="searchUsers">搜索</el-button>

        <!-- 用户列表 -->
        <el-table :data="users" stripe>
            <el-table-column prop="id" label="用户ID" width="100"></el-table-column>
            <el-table-column prop="username" label="用户名" width="120"></el-table-column>
            <el-table-column prop="phonenumber" label="手机号码"></el-table-column>
            <el-table-column prop="policyholder_name" label="姓名" width="120"></el-table-column>
            <el-table-column prop="policyholder_id_number" label="身份证号"></el-table-column>
            <el-table-column prop="policyholder_email" label="邮箱地址"></el-table-column>
            <el-table-column label="操作">
                <template #default="scope">
                    <el-button @click="deleteUser(scope.row.id)">删除</el-button>
                </template>
            </el-table-column>
        </el-table>
    </div>
</template>

<script setup>
    import { ref, onMounted } from 'vue';
    import requestUtil from '@/util/request';
    import { ElMessage } from 'element-plus';

    // 搜索关键字
    const searchQuery = ref('');
    // 用户列表
    const users = ref([]);

    // 搜索用户
    const searchUsers = async () => {
        try {
            const response = await requestUtil.get(
                `user/search?query=${searchQuery.value}`
            );
            users.value = response.data.data;
        } catch (error) {
            ElMessage.error('搜索用户失败');
        }
    };

    // 删除用户
    const deleteUser = async (userId) => {
        try {
            await requestUtil.del(`user/delete/${userId}/`);
            ElMessage.success('用户删除成功');
            searchUsers();
        } catch (error) {
            console.error('删除用户失败:', error);
            ElMessage.error('删除用户失败');
        }
    };

    // 页面加载时获取所有用户
    onMounted(async () => {
        await searchUsers();
    });
</script>

<style scoped>
    /* 可根据需要添加样式 */
</style>