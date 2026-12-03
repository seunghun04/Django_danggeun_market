from django.urls import path

from . import views


urlpatterns = [

    path(
        "",
        views.main,
        name="main"
    ), 

    path(
        "state/",
        views.state,
        name="state"

    ),
    # 기존 회원가입 / 로그인 / 로그아웃
    path(
        "signup/",
        views.signup,
        name="signup"
    ),

    path(
        "login/",
        views.login_view,
        name="login"
    ),

    path(
        "logout/",
        views.logout_view,
        name="logout"
    ),

    # 상품 목록
    path(
        "products/",
        views.product_list,
        name="product_list"
    ),

    # 상품 등록
    path(
        "products/new/",
        views.product_create,
        name="product_create"
    ),

    # 상품 상세
    path(
        "products/<int:product_id>/",
        views.product_detail,
        name="product_detail"
    ),

    # 상품 수정
    path(
        "products/<int:product_id>/edit/",
        views.product_update,
        name="product_update"
    ),

    # 상품 삭제
    path(
        "products/<int:product_id>/delete/",
        views.product_delete,
        name="product_delete"
    ),

    # 찜하기 / 찜 취소
    path(
        "products/<int:product_id>/wishlist/",
        views.wishlist_toggle,
        name="wishlist_toggle"
    ),

    # 판매자와 채팅 시작
    path(
        "products/<int:product_id>/chat/",
        views.chat_start,
        name="chat_start"
    ),

    # 내 채팅 목록
    path(
        "chats/",
        views.chat_list,
        name="chat_list"
    ),

    # 거래 상태 / 거래완료(구매자 선택) / 거래 후기
    path(
        "products/<int:product_id>/status/",
        views.product_status,
        name="product_status"
    ),

    path(
        "products/<int:product_id>/sold/",
        views.product_sold,
        name="product_sold"
    ),

    path(
        "products/<int:product_id>/review/",
        views.review_create,
        name="review_create"
    ),

    # 커뮤니티 (동네생활)
    path(
        "community/",
        views.community_list,
        name="community_list"
    ),

    path(
        "community/new/",
        views.community_create,
        name="community_create"
    ),

    path(
        "community/<int:post_id>/",
        views.community_detail,
        name="community_detail"
    ),

    path(
        "community/<int:post_id>/edit/",
        views.community_update,
        name="community_update"
    ),

    path(
        "community/<int:post_id>/delete/",
        views.community_delete,
        name="community_delete"
    ),

    path(
        "community/<int:post_id>/like/",
        views.community_like_toggle,
        name="community_like_toggle"
    ),

    path(
        "community/<int:post_id>/comments/",
        views.community_comment_create,
        name="community_comment_create"
    ),

    path(
        "community/comments/<int:comment_id>/delete/",
        views.community_comment_delete,
        name="community_comment_delete"
    ),

    # 사주 / 오늘의 운세
    path(
        "fortune/",
        views.fortune,
        name="fortune"
    ),

    # 현재 날씨 (기상청 API)
    path(
        "api/weather/",
        views.weather_api,
        name="weather_api"
    ),

    # 마이페이지
    path(
        "mypage/",
        views.mypage,
        name="mypage"
    ),

    # 채팅방
    path(
        "chats/<int:room_id>/",
        views.chat_room,
        name="chat_room"
    ),
]
