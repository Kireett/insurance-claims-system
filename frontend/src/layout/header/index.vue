<template>
    <div class="header">
        <!-- 左侧 Logo 或标题 -->
        <div class="header-left">
            <span class="logo" @click="handleLogoClick">保险管理系统</span>
        </div>

        <!-- 中间搜索框 -->
        <div class="header-center">
            <el-input
                    v-model="searchQuery"
                    placeholder="请输入保险名称或描述"
                    class="search-input"
                    @keyup.enter="handleSearch"
            >
                <el-button
                        slot="append"
                        icon="el-icon-search"
                        @click="handleSearch"
                />
            </el-input>
        </div>

    </div>
</template>

<script>
    export default {
        data() {
            return {
                searchQuery: ''  // 查询内容
            };
        },
        methods: {
            // 触发查询事件
            handleSearch() {
                if (this.searchQuery.trim() === '') {
                    // 如果查询内容为空，提示用户
                    this.$message.warning('请输入查询内容');
                    return;
                }
                this.$emit('search', this.searchQuery);  // 将查询内容传递给父组件
            },
            // 点击 Logo 或标题时触发
            handleLogoClick() {
                this.searchQuery = '';  // 清空搜索框
                this.$emit('reset');    // 通知父组件重置搜索条件
            }
        }
    };
</script>

<style scoped>
    .header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 0 20px;
        background-color: #fff;
        box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);
        height: 60px;
    }

    .header-left {
        display: flex;
        align-items: center;
    }

    .logo {
        font-size: 20px;
        font-weight: bold;
        color: #2d3a4b;
    }

    .header-center {
        flex: 1;
        margin: 0 20px;
        max-width: 500px;
    }

    .search-input {
        width: 100%;
    }

    .header-right {
        display: flex;
        align-items: center;
    }

    .el-dropdown-link {
        cursor: pointer;
        display: flex;
        align-items: center;
    }
</style>