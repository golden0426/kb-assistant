def user_info(request):
    """向模板注入用户登录信息"""
    info = request.session.get('info')
    return {'session_info': info}
