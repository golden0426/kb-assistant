from django.db import models


class UserInfo(models.Model):
    """用户模型"""
    name = models.CharField(verbose_name='用户名', max_length=32, unique=True)
    password = models.CharField(verbose_name='密码', max_length=128)
    create_time = models.DateTimeField(verbose_name='注册时间', auto_now_add=True)

    class Meta:
        verbose_name = '用户信息'
        verbose_name_plural = verbose_name

    def __str__(self):
        return self.name


class KnowledgeDoc(models.Model):
    """知识库文档模型"""
    title = models.CharField(verbose_name='文档标题', max_length=128)
    file = models.FileField(verbose_name='文档文件', upload_to='documents/')
    chunk_count = models.IntegerField(verbose_name='切分片段数', default=0)
    is_indexed = models.BooleanField(verbose_name='是否已向量化', default=False)
    upload_time = models.DateTimeField(verbose_name='上传时间', auto_now_add=True)

    class Meta:
        verbose_name = '知识库文档'
        verbose_name_plural = verbose_name
        ordering = ['-upload_time']

    def __str__(self):
        return self.title


class ChatRecord(models.Model):
    """对话记录模型"""
    user = models.ForeignKey(verbose_name='用户', to='UserInfo', on_delete=models.CASCADE, null=True, blank=True)
    session_key = models.CharField(verbose_name='会话标识', max_length=64, default='')
    question = models.TextField(verbose_name='用户提问')
    answer = models.TextField(verbose_name='AI回答')
    create_time = models.DateTimeField(verbose_name='提问时间', auto_now_add=True)

    class Meta:
        verbose_name = '对话记录'
        verbose_name_plural = verbose_name
        ordering = ['-create_time']

    def __str__(self):
        return f"{self.question[:30]}..."
