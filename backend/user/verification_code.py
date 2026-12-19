import random
import string
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from scipy import ndimage


class VerificationCodeGenerator:
    def __init__(self):
        # 宽度
        self.width = 120
        # 高度
        self.height = 40
        # 长度
        self.code_length = 4
        # 字体大小
        self.font_size = 24
        # 字符的字体文件路径
        self.font_path = 'arial.ttf'
        # 用于存储验证码的会话键
        self.session_key = 'verification_code'

    def generate_code(self):
        """生成随机验证码(包含字母与数字)"""
        chars = string.ascii_letters + string.digits
        return ''.join(random.choice(chars) for _ in range(self.code_length))

    def apply_convolve_effect(self, image):
        """应用卷积效果：使用特定的卷积核处理图片，增强图片的边缘和对比度"""
        # 定义卷积核
        kernel = np.array([
            [0, -1, 0],
            [-1, 5, -1],
            [0, -1, 0]
        ])
        img_array = np.array(image)
        channels = []
        for channel in range(img_array.shape[2]):
            convolved = ndimage.convolve(img_array[:, :, channel], kernel)
            channels.append(convolved)
        convolved_image = np.stack(channels, axis=2)
        return Image.fromarray(convolved_image.astype(np.uint8))

    def create_image(self, code):
        """创建验证码图片：在白色背景上绘制干扰线、验证码字符，应用卷积效果并添加噪点"""
        image = Image.new('RGB', (self.width, self.height), (255, 255, 255))
        draw = ImageDraw.Draw(image)
        font = ImageFont.truetype(self.font_path, self.font_size)
        # 绘制干扰线
        for _ in range(5):
            x1 = random.randint(0, self.width)
            y1 = random.randint(0, self.height)
            x2 = random.randint(0, self.width)
            y2 = random.randint(0, self.height)
            draw.line((x1, y1, x2, y2), fill=self.random_color())
        # 绘制验证码字符
        for i, char in enumerate(code):
            x = 10 + i * 25 + random.randint(-5, 5)
            y = 5 + random.randint(-5, 5)
            draw.text((x, y), char, font=font, fill=self.random_color())
        image = self.apply_convolve_effect(image)
        # 添加噪点
        for _ in range(100):
            x = random.randint(0, self.width)
            y = random.randint(0, self.height)
            draw.point((x, y), fill=self.random_color())

        return image

    def random_color(self):
        """生成随机颜色"""
        return (random.randint(0, 150), random.randint(0, 150), random.randint(0, 150))

    def get_verification_code(self, request):
        """生成并返回验证码图片"""
        # 生成随机验证码
        code = self.generate_code()
        # 将验证码存储在会话中
        request.session["verification_code"] = code
        # 创建验证码图片
        image = self.create_image(code)
        # 创建字节流对象
        buf = BytesIO()
        # 将图片保存到字节流中，格式为JPEG
        image.save(buf, 'jpeg')
        # 文件指针移动到字节流的开头
        buf.seek(0)
        return buf