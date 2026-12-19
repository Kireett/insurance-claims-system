<template>
  <div class="login">
    <el-form ref="loginRef" :model="loginForm" :rules="loginRules" class="login-form" v-if="!showRegister">
      <h3 class="title">保险理赔服务系统</h3>

      <el-form-item prop="username">
        <el-input
                v-model="loginForm.username"
                type="text"
                size="large"
                auto-complete="off"
                placeholder="账号"
        >
        </el-input>
      </el-form-item>
      <el-form-item prop="password">
        <el-input
                v-model="loginForm.password"
                type="password"
                size="large"
                auto-complete="off"
                placeholder="密码"
        >
        </el-input>
      </el-form-item>

      <el-form-item prop="verification_code">
        <el-input
                v-model="loginForm.verification_code"
                type="text"
                size="large"
                auto-complete="off"
                placeholder="验证码"
                style="width: 60%; margin-right: 10px"
        >
        </el-input>
        <img
                :src="loginVerificationCodeUrl"
                @click="refreshLoginVerificationCode"
                alt="验证码"
                style="height: 40px; cursor: pointer; vertical-align: middle"
        >
      </el-form-item>

        <el-checkbox v-model="loginForm.rememberMe" style="margin:0px 0px 25px 0px;">记住用户名</el-checkbox>
      <el-form-item style="width:100%;">
        <el-button
                size="large"
                type="primary"
                style="width:100%;"
                @click.prevent="handleLogin"
        >
          <span>登 录</span>
        </el-button>
        <div style="text-align: center; margin-top: 10px;">
          <el-button type="text" @click="showRegister = true">没有账号？立即注册</el-button>
        </div>
      </el-form-item>
    </el-form>

    <!-- 注册表单 -->
    <el-form ref="registerRef" :model="registerForm" :rules="registerRules" class="login-form" v-else>
      <h3 class="title">用户注册</h3>

      <el-form-item prop="username">
        <el-input
                v-model="registerForm.username"
                type="text"
                size="large"
                auto-complete="off"
                placeholder="请输入用户名"
        >
        </el-input>
      </el-form-item>

      <el-form-item prop="password">
        <el-input
                v-model="registerForm.password"
                type="password"
                size="large"
                auto-complete="off"
                placeholder="请输入密码"
        >
        </el-input>
      </el-form-item>

      <el-form-item prop="confirmPassword">
        <el-input
                v-model="registerForm.confirmPassword"
                type="password"
                size="large"
                auto-complete="off"
                placeholder="请确认密码"
        >
        </el-input>
      </el-form-item>

      <el-form-item prop="phone">
        <el-input
                v-model="registerForm.phone"
                type="text"
                size="large"
                auto-complete="off"
                placeholder="请输入手机号"
        >
        </el-input>
      </el-form-item>

      <el-form-item prop="email">
        <el-input
                v-model="registerForm.email"
                type="text"
                size="large"
                auto-complete="off"
                placeholder="请输入邮箱"
        >
        </el-input>
      </el-form-item>

      <el-form-item prop="verification_code">
        <el-input
                v-model="registerForm.verification_code"
                type="text"
                size="large"
                auto-complete="off"
                placeholder="验证码"
                style="width: 60%; margin-right: 10px"
        >
        </el-input>
        <img
                :src="registerVerificationCodeUrl"
                @click="refreshRegisterVerificationCode"
                alt="验证码"
                style="height: 40px; cursor: pointer; vertical-align: middle"
        >
      </el-form-item>

      <el-form-item style="width:100%;">
        <el-button
                size="large"
                type="primary"
                style="width:100%;"
                @click.prevent="handleRegister"
        >
          <span>注 册</span>
        </el-button>
        <div style="text-align: center; margin-top: 10px;">
          <el-button type="text" @click="showRegister = false">已有账号？立即登录</el-button>
        </div>
      </el-form-item>
    </el-form>

    <!--  底部  -->
    <div class="el-login-footer">
      <span>2025</span>
    </div>
  </div>
</template>

<script setup>
  import {ref} from 'vue'
  import requestUtil from '@/util/request'
  import qs from 'qs'
  import {ElMessage} from 'element-plus'
  import Cookies from "js-cookie";
  import router from '@/router'

  const loginForm = ref({
    username: '',
    password: '',
    rememberMe: false,
    verification_code: ''
  });

  const registerForm = ref({
    username: '',
    password: '',
    confirmPassword: '',
    phone: '',
    email: '',
    id_number: '',
    name: '',
    verification_code: ''
  });

  const showRegister = ref(false);
  const loginRef = ref(null);
  const registerRef = ref(null);

  // 验证码URL
  const loginVerificationCodeUrl = ref('http://127.0.0.1:8000/user/verification_code?' + Date.now());
  const registerVerificationCodeUrl = ref('http://127.0.0.1:8000/user/verification_code?' + Date.now());

  const loginRules = {
    username: [{required: true, trigger: "blur", message: "请输入您的账号"}],
    password: [{required: true, trigger: "blur", message: "请输入您的密码"}],
    verificationCode: [{required: true, trigger: "blur", message: "请输入验证码"}]
  };

  const validatePassword = (rule, value, callback) => {
    if (value === '') {
      callback(new Error('请再次输入密码'));
    } else if (value !== registerForm.value.password) {
      callback(new Error('两次输入密码不一致!'));
    } else {
      callback();
    }
  };

  const registerRules = {
    username: [
      {required: true, trigger: "blur", message: "请输入用户名"},
      {min: 4, max: 20, message: '长度在 4 到 20 个字符', trigger: 'blur'}
    ],
    password: [
      {required: true, trigger: "blur", message: "请输入密码"},
      {min: 6, max: 20, message: '长度在 6 到 20 个字符', trigger: 'blur'}
    ],
    confirmPassword: [
      {required: true, trigger: "blur", validator: validatePassword}
    ],
    phone: [
      {required: true, message: '请输入手机号码', trigger: 'blur'},
      {pattern: /^1[3-9]\d{9}$/, message: '请输入正确的手机号码', trigger: 'blur'}
    ],
    email: [
      {required: true, message: '请输入邮箱地址', trigger: 'blur'},
      {type: 'email', message: '请输入正确的邮箱地址', trigger: ['blur', 'change']}
    ],
    id_number: [
      { required: true, message: '请输入身份证号', trigger: 'blur' },
      { pattern: /^\d{17}[\dXx]$/, message: '请输入有效的身份证号', trigger: 'blur' }
    ],
    name: [
      { required: true, message: '请输入真实姓名', trigger: 'blur' }
    ],
    verificationCode: [
      {required: true, trigger: "blur", message: "请输入验证码"}
    ]
  };

  // 刷新登录验证码
  const refreshLoginVerificationCode = () => {
    loginVerificationCodeUrl.value = `http://127.0.0.1:8000/user/verification_code?t=${Date.now()}`;
    loginForm.value.verificationCode = '';
  };

  // 刷新注册验证码
  const refreshRegisterVerificationCode = () => {
    registerVerificationCodeUrl.value = `http://127.0.0.1:8000/user/verification_code?t=${Date.now()}`;
    registerForm.value.verificationCode = '';
  };

  const handleLogin = () => {
    loginRef.value.validate(async (valid) => {
      if (valid) {
        // 先验证验证码
        try {
          let verifyRes = await requestUtil.post("user/verify_code/", qs.stringify(loginForm.value), {
            headers: {
              'Content-Type': 'application/x-www-form-urlencoded'
            },
            // 如果是跨域请求，需要设置 withCredentials 为 true 以携带 Cookie
            withCredentials: true
          });
          console.log(verifyRes.data.code)

          if (verifyRes.data.code !== 200) {
            ElMessage.error('验证码错误!');
            refreshLoginVerificationCode();
            return;
          }

          // 验证码正确，继续登录流程
          let result = await requestUtil.post("user/login", qs.stringify({
            username: loginForm.value.username,
            password: loginForm.value.password
          }))
          let data = result.data
          if (data.code === 200) {
            ElMessage.success(data.info)
            window.sessionStorage.setItem("currentUser", JSON.stringify(data.user))
            window.sessionStorage.setItem("insurance", JSON.stringify(data.insurance));
            // 只记住用户名；密码等敏感凭据不写入 Cookie 或前端存储
            if (loginForm.value.rememberMe) {
              Cookies.set("username", loginForm.value.username, {expires: 30});
              Cookies.set("rememberMe", loginForm.value.rememberMe, {expires: 30});
              Cookies.remove("password");
            } else {
              // 否则移除
              Cookies.remove("username");
              Cookies.remove("password");
              Cookies.remove("rememberMe");
            }
            // 判断用户是否为管理员
            if (data.user.is_admin || data.user.role === 'adjuster') {
              router.replace("/admin") // 假设管理员页面路径为 /admin
            } else {
              router.replace("/")
            }
          } else {
            ElMessage.error(data.info)
            refreshLoginVerificationCode();
          }
        } catch (error) {
          ElMessage.error('验证码验证失败，请重试');
          console.log(error)
          refreshLoginVerificationCode();
        }
      } else {
        console.log("验证失败")
      }
    })
  }

  const handleRegister = async () => {
    registerRef.value.validate(async (valid) => {
      if (valid) {
        try {
          // 先验证验证码
          const verifyRes = await requestUtil.post("user/verify_code", {
            verification_code: registerForm.value.verificationCode
          });

          if (verifyRes.data.code !== 200) {
            ElMessage.error('验证码错误!');
            refreshRegisterVerificationCode();
            return;
          }

          // 验证码正确，继续注册流程
          const {confirmPassword, ...registerData} = registerForm.value;
          let result = await requestUtil.post("user/register", registerData);
          let data = result.data;
          if (data.code === 200) {
            ElMessage.success("注册成功，请登录");
            showRegister.value = false;
            // 自动填充用户名
            loginForm.value.username = registerForm.value.username;
            // 清空注册表单
            registerForm.value = {
              username: '',
              password: '',
              confirmPassword: '',
              phone: '',
              email: '',
              id_number: '',
              name: '',
              verificationCode: ''
            };
            refreshRegisterVerificationCode();
          } else {
            ElMessage.error(data.info || "注册失败");
            refreshRegisterVerificationCode();
          }
        } catch (error) {
          ElMessage.error('验证码验证失败，请重试');
          refreshRegisterVerificationCode();
        }
      }
    });
  }

  function getCookie() {
    const username = Cookies.get("username");
    const rememberMe = Cookies.get("rememberMe");
    loginForm.value = {
      username: username === undefined ? loginForm.value.username : username,
      password: '',
      rememberMe: rememberMe === undefined ? false : rememberMe === 'true',
      verificationCode: ''
    };
  }

  getCookie();
</script>

<style lang="scss" scoped>
  a{
    color:white
  }
  .login {
    display: flex;
    justify-content: center;
    align-items: center;
    height: 100%;
    background-image: url("../assets/images/bg.jpg");
    background-size: cover;
  }
  .title {
    margin: 0px auto 30px auto;
    text-align: center;
    color: #707070;
  }

  .login-form {
    border-radius: 6px;
    background: #ffffff;
    width: 400px;
    padding: 25px 25px 5px 25px;

    .el-input {
      height: 40px;

      input {
        display: inline-block;
        height: 40px;
      }
    }
    .input-icon {
      height: 39px;
      width: 14px;
      margin-left: 0px;
    }

  }
  .login-tip {
    font-size: 13px;
    text-align: center;
    color: #bfbfbf;
  }
  .login-code {
    width: 33%;
    height: 40px;
    float: right;
    img {
      cursor: pointer;
      vertical-align: middle;
    }
  }
  .el-login-footer {
    height: 40px;
    line-height: 40px;
    position: fixed;
    bottom: 0;
    width: 100%;
    text-align: center;
    color: #fff;
    font-family: Arial;
    font-size: 12px;
    letter-spacing: 1px;
  }
  .login-code-img {
    height: 40px;
    padding-left: 12px;
  }
</style>
