from django.urls import path
from app01 import views

urlpatterns = [
    # 首页
    path('', views.index, name='index'),
    path('home/', views.index, name='home'),
    # 用户认证
    path('login/', views.login, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register, name='register'),
    # 问答
    path('chat/', views.chat, name='chat'),
    path('chat/ask/', views.chat_ask, name='chat_ask'),
    path('chat/history/', views.chat_history, name='chat_history'),
    # 知识库管理
    path('docs/', views.doc_list, name='doc_list'),
    path('docs/upload/', views.doc_upload, name='doc_upload'),
    path('docs/rebuild/', views.doc_rebuild, name='doc_rebuild'),
    path('docs/delete/<int:doc_id>/', views.doc_delete, name='doc_delete'),
]
