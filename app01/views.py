from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib import messages
from django.contrib.auth.hashers import make_password, check_password
from app01 import models
from app01 import rag
import json
import os
from django.conf import settings


def index(request):
    """首页"""
    doc_count = models.KnowledgeDoc.objects.count()
    try:
        stats = rag.get_collection_stats()
        vector_count = stats.get('row_count', 0)
    except Exception:
        vector_count = 0
    return render(request, 'index.html', {
        'doc_count': doc_count,
        'vector_count': vector_count,
    })


# ============ 用户认证 ============
def login(request):
    """登录"""
    if request.method == 'GET':
        return render(request, 'login.html')

    name = request.POST.get('name', '').strip()
    password = request.POST.get('password', '')

    user = models.UserInfo.objects.filter(name=name).first()
    if not user:
        messages.error(request, '用户名不存在')
        return render(request, 'login.html')

    if not check_password(password, user.password) and password != user.password:
        messages.error(request, '密码错误')
        return render(request, 'login.html')

    request.session['info'] = {'id': user.id, 'name': user.name}
    request.session.set_expiry(7 * 24 * 3600)
    return redirect('/chat/')


def logout_view(request):
    """退出登录"""
    request.session.clear()
    return redirect('/login/')


def register(request):
    """注册"""
    if request.method == 'GET':
        return render(request, 'register.html')

    name = request.POST.get('name', '').strip()
    password = request.POST.get('password', '')

    if len(name) < 2:
        messages.error(request, '用户名至少2个字符')
        return render(request, 'register.html')
    if len(password) < 6:
        messages.error(request, '密码至少6位')
        return render(request, 'register.html')
    if models.UserInfo.objects.filter(name=name).exists():
        messages.error(request, '用户名已存在')
        return render(request, 'register.html')

    user = models.UserInfo.objects.create(
        name=name,
        password=make_password(password),
    )
    request.session['info'] = {'id': user.id, 'name': user.name}
    return redirect('/chat/')


# ============ 问答 ============
def chat(request):
    """问答页面"""
    info = request.session.get('info')
    if not info:
        return redirect('/login/')
    return render(request, 'chat.html')


@csrf_exempt
def chat_ask(request):
    """接收问题并返回回答（AJAX 接口）"""
    if request.method != 'POST':
        return JsonResponse({'error': '仅支持 POST 请求'}, status=405)

    body = json.loads(request.body)
    query = body.get('query', '').strip()
    if not query:
        return JsonResponse({'error': '问题不能为空'}, status=400)

    try:
        answer, hits = rag.generate_answer(query)

        # 保存对话记录
        info = request.session.get('info')
        user = None
        if info:
            user = models.UserInfo.objects.filter(id=info['id']).first()
        session_key = request.session.session_key or ''
        models.ChatRecord.objects.create(
            user=user,
            session_key=session_key,
            question=query,
            answer=answer,
        )

        # 构造检索结果
        sources = []
        for hit in hits:
            sources.append({
                'text': hit['entity']['text'][:200],
                'source': hit['entity'].get('source', 'unknown'),
                'chunk_id': hit['entity'].get('chunk_id', 0),
                'score': round(hit['distance'], 4),
            })

        return JsonResponse({'answer': answer, 'sources': sources})
    except Exception as e:
        return JsonResponse({'error': f'生成回答失败: {str(e)}'}, status=500)


def chat_history(request):
    """历史对话记录"""
    info = request.session.get('info')
    if not info:
        return redirect('/login/')
    records = models.ChatRecord.objects.filter(user_id=info['id'])[:50]
    return render(request, 'chat_history.html', {'records': records})


# ============ 知识库管理 ============
def doc_list(request):
    """知识库文档列表"""
    docs = models.KnowledgeDoc.objects.all()
    try:
        stats = rag.get_collection_stats()
        vector_count = stats.get('row_count', 0)
    except Exception:
        vector_count = 0
    return render(request, 'doc_list.html', {
        'docs': docs,
        'vector_count': vector_count,
    })


def doc_upload(request):
    """上传文档并建立向量索引"""
    if request.method == 'GET':
        return render(request, 'doc_upload.html')

    title = request.POST.get('title', '').strip()
    uploaded_file = request.FILES.get('file')
    if not title or not uploaded_file:
        messages.error(request, '标题和文件不能为空')
        return render(request, 'doc_upload.html')

    # 保存文件到数据库记录
    doc = models.KnowledgeDoc.objects.create(title=title, file=uploaded_file)

    try:
        # 向量化并写入 Milvus
        file_path = doc.file.path
        chunk_count = rag.index_document(file_path, source_name=title)
        doc.chunk_count = chunk_count
        doc.is_indexed = True
        doc.save()
        messages.success(request, f'文档上传成功，切分为 {chunk_count} 个片段并已向量化')
        return redirect('/docs/')
    except Exception as e:
        messages.error(request, f'向量化失败: {str(e)}')
        return redirect('/docs/')


def doc_rebuild(request):
    """重建向量索引"""
    if request.method == 'GET':
        return redirect('/docs/')
    try:
        rag.ensure_collection()
        docs = models.KnowledgeDoc.objects.filter(is_indexed=True)
        total = 0
        for doc in docs:
            count = rag.index_document(doc.file.path, source_name=doc.title)
            total += count
        messages.success(request, f'重建成功，共索引 {total} 个片段')
    except Exception as e:
        messages.error(request, f'重建失败: {str(e)}')
    return redirect('/docs/')


def doc_delete(request, doc_id):
    """删除文档"""
    doc = get_object_or_404(models.KnowledgeDoc, id=doc_id)
    # 删除文件
    if doc.file and os.path.isfile(doc.file.path):
        os.remove(doc.file.path)
    doc.delete()
    messages.success(request, '文档已删除（需重建索引以更新向量库）')
    return redirect('/docs/')
