from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.db.models import Count, F, Q, Sum
from django.utils import timezone
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from .models import Product, Wishlist, ChatRoom, Profile
from .forms import SignUpForm, ProductForm
from .storage import upload_product_image
from .categories import get_subcategories
from .forms import FortuneForm, CommunityPostForm, CommunityCommentForm
from .models import CommunityPost, CommunityComment, CommunityLike, TradeReview
from .forms import TradeReviewForm
from .manner import manner_info
from django.core.paginator import Paginator
from django.urls import reverse
from datetime import timedelta
from . import saju as saju_lib
from .weather import DEFAULT_LOCATION, WeatherError, get_current_weather
from django.http import JsonResponse
from django.db import transaction
from django.utils.http import url_has_allowed_host_and_scheme


def get_safe_next_url(request):
    """로그인 후 돌아갈 주소(next)가 우리 사이트 주소일 때만 사용"""

    next_url = (
        request.POST.get("next")
        or request.GET.get("next")
        or ""
    )

    if next_url and url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return next_url

    return ""


def save_product_image(form, product, image, user_id, folder="products"):
    """
    Supabase에 사진을 올리고 URL을 저장합니다.
    실패하면 500 오류 대신 폼에 오류 메시지를 표시하도록 False를 돌려줍니다.
    """

    try:
        product.image_url = upload_product_image(image, user_id, folder)
    except Exception:
        form.add_error(
            "image",
            "사진 업로드에 실패했습니다. 잠시 후 다시 시도해 주세요."
        )
        return False

    return True


def state(request):
    return HttpResponse("server OK", content_type = "text/plain")

def main(request):

    search_query = request.GET.get("q", "").strip()
    sort = request.GET.get("sort", "latest")

    # 등록된 상품 전체 조회
    products = Product.objects.select_related("seller").all()

    # 검색어가 있으면 필터링
    if search_query:
        products = products.filter(
            Q(title__icontains=search_query) |
            Q(content__icontains=search_query) |
            Q(region__icontains=search_query)
        )

    # 정렬
    if sort == "popular":
        products = products.order_by(
            "-view_count",
            "-created_at"
        )
    else:
        sort = "latest"
        products = products.order_by("-created_at")

    # 검색된 상품 개수
    product_count = products.count()

    # 히어로 영역에 보여줄 최신 상품
    featured_product = (
        Product.objects
        .order_by("-created_at")
        .first()
    )

    return render(
        request,
        "market/main.html",
        {
            "products": products,
            "product_count": product_count,
            "featured_product": featured_product,
            "q": search_query,
            "sort": sort,
        }
    )



def signup(request):

    if request.user.is_authenticated:
        return redirect("main")

    if request.method == "POST":

        form = SignUpForm(request.POST)

        if form.is_valid():

            # User와 Profile을 한 번에 저장 (중간에 실패하면 둘 다 취소)
            with transaction.atomic():
                user = form.save()

            login(
                request,
                user
            )

            return redirect("main")

    else:
        form = SignUpForm()

    return render(
        request,
        "market/signup.html",
        {
            "form": form
        }
    )

def login_view(request):

    next_url = get_safe_next_url(request)

    if request.user.is_authenticated:

        return redirect(
            next_url or "main"
        )


    if request.method == "POST":

        username = request.POST.get(
            "username"
        )

        password = request.POST.get(
            "password"
        )


        user = authenticate(
            request,
            username=username,
            password=password
        )


        if user is not None:

            login(
                request,
                user
            )

            # 로그인 전에 가려던 페이지가 있으면 그곳으로 이동
            return redirect(
                next_url or "main"
            )


        messages.error(
            request,
            "아이디 또는 비밀번호가 올바르지 않습니다."
        )


    return render(
        request,
        "market/login.html",
        {
            "next": next_url
        }
    )

def logout_view(request):

    if request.method == "POST":
        logout(request)

    return redirect("main")

def product_list(request):
    products = Product.objects.select_related("seller").all()

    # 카테고리 필터 (?category=대분류&sub=소분류)
    category = request.GET.get("category", "").strip()
    subcategory = request.GET.get("sub", "").strip()
    subcategories = get_subcategories(category)

    if subcategories is None:
        # 목록에 없는 카테고리는 무시하고 전체 상품 표시
        category = ""
        subcategory = ""
    else:
        products = products.filter(category=category)

        if subcategory in subcategories:
            products = products.filter(subcategory=subcategory)
        else:
            subcategory = ""

    return render(
        request,
        "market/product_list.html",
        {
            "products": products,
            "current_category": category,
            "current_subcategory": subcategory,
            "subcategories": subcategories or [],
        }
    )


@login_required
def product_create(request):
    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES)

        if form.is_valid():
            product = form.save(commit=False)
            product.seller = request.user

            image = form.cleaned_data.get("image")

            upload_ok = True

            if image:
                upload_ok = save_product_image(
                    form,
                    product,
                    image,
                    request.user.id
                )

            if upload_ok:
                product.save()

                return redirect(
                    "product_detail",
                    product_id=product.id
                )
    else:
        form = ProductForm()

    return render(
        request,
        "market/product_form.html",
        {
            "form": form,
            "page_title": "중고상품 등록"
        }
    )


def product_detail(request, product_id):
    product = get_object_or_404(Product, id=product_id)

    Product.objects.filter(id=product.id).update(
        view_count=F("view_count") + 1
    )

    product.refresh_from_db(fields=["view_count"])

    is_wished = False

    if request.user.is_authenticated:
        is_wished = Wishlist.objects.filter(
            user=request.user,
            product=product
        ).exists()

    # 거래완료 후 판매자/구매자가 서로 후기를 남길 수 있는지
    can_review = False
    my_review = None

    if (
        request.user.is_authenticated
        and product.is_sold
        and product.buyer_id
        and request.user.id in (product.seller_id, product.buyer_id)
    ):
        my_review = TradeReview.objects.filter(
            product=product,
            reviewer=request.user
        ).first()
        can_review = my_review is None

    return render(
        request,
        "market/product_detail.html",
        {
            "product": product,
            "is_wished": is_wished,
            "seller_manner": manner_info(product.seller),
            "can_review": can_review,
            "my_review": my_review,
            "status_choices": Product.STATUS_CHOICES,
        }
    )


@login_required
def product_update(request, product_id):

    product = get_object_or_404(
        Product,
        id=product_id
    )

    if product.seller != request.user:
        raise PermissionDenied

    if request.method == "POST":

        form = ProductForm(
            request.POST,
            request.FILES,
            instance=product
        )

        if form.is_valid():

            product = form.save(
                commit=False
            )

            image = form.cleaned_data.get(
                "image"
            )

            upload_ok = True

            if image:

                upload_ok = save_product_image(
                    form,
                    product,
                    image,
                    request.user.id
                )

            if upload_ok:

                product.save()

                return redirect(
                    "product_detail",
                    product_id=product.id
                )

    else:

        form = ProductForm(
            instance=product
        )

    return render(
        request,
        "market/product_form.html",
        {
            "form": form,
            "page_title": "상품 수정",
        }
    )


@login_required
def product_delete(request, product_id):

    product = get_object_or_404(
        Product,
        id=product_id
    )

    if product.seller != request.user:
        raise PermissionDenied

    if request.method == "POST":

        product.delete()

        return redirect(
            "product_list"
        )

    return render(
        request,
        "market/product_delete.html",
        {
            "product": product
        }
    )

@login_required
def chat_list(request):

    rooms = (
        ChatRoom.objects
        .filter(
            Q(seller=request.user)
            |
            Q(buyer=request.user)
        )
        .select_related(
            "product",
            "seller",
            "buyer"
        )
        .order_by("-created_at")
    )

    return render(
        request,
        "market/chat_list.html",
        {
            "rooms": rooms
        }
    )

@login_required
def wishlist_toggle(request, product_id):

    product = get_object_or_404(
        Product,
        id=product_id
    )

    if product.seller == request.user:

        return redirect(
            "product_detail",
            product_id=product.id
        )

    if request.method == "POST":

        wishlist, created = (
            Wishlist.objects
            .get_or_create(
                user=request.user,
                product=product
            )
        )

        if not created:
            wishlist.delete()

    return redirect(
        "product_detail",
        product_id=product.id
    )


@login_required
def chat_start(request, product_id):

    product = get_object_or_404(
        Product,
        id=product_id
    )

    if product.seller == request.user:

        return redirect(
            "product_detail",
            product_id=product.id
        )

    room, created = (
        ChatRoom.objects
        .get_or_create(
            product=product,
            buyer=request.user,
            defaults={
                "seller": product.seller
            }
        )
    )

    return redirect(
        "chat_room",
        room_id=room.id
    )

@login_required
def chat_room(request, room_id):

    room = get_object_or_404(
        ChatRoom.objects.select_related(
            "product",
            "seller",
            "buyer"
        ),
        id=room_id
    )

    if (
        request.user != room.seller
        and
        request.user != room.buyer
    ):
        raise PermissionDenied

    chat_messages = (
        room.messages
        .select_related("sender")
        .all()
    )

    return render(
        request,
        "market/chat_room.html",
        {
            "room": room,
            "chat_messages": chat_messages,
        }
    )


# =========================================
# 마이페이지 (번개장터 '내 상점' 형식)
# - DB 구조 변경 없이 기존 모델만 조회합니다.
# =========================================

MYPAGE_SORT_OPTIONS = {
    "latest": ("최신순", ["-created_at"]),
    "popular": ("인기순", ["-view_count", "-created_at"]),
    "low": ("낮은 가격순", ["price", "-created_at"]),
    "high": ("높은 가격순", ["-price", "-created_at"]),
}


@login_required
def mypage(request):

    user = request.user

    # 탭: selling(판매상품) / wishlist(찜한 상품) / posts(커뮤니티 내 글)
    tab = request.GET.get("tab", "selling")
    if tab not in ("selling", "wishlist", "posts", "purchases", "reviews"):
        tab = "selling"

    # 정렬: 잘못된 값이 들어오면 최신순
    sort = request.GET.get("sort", "latest")
    if sort not in MYPAGE_SORT_OPTIONS:
        sort = "latest"

    # 프로필 (관리자 계정처럼 Profile이 없는 사용자도 오류 없이 처리)
    profile = Profile.objects.filter(user=user).first()

    masked_phone = ""
    if profile and profile.phone:
        digits = profile.phone.replace("-", "")
        if len(digits) >= 8:
            masked_phone = f"{digits[:3]}-****-{digits[-4:]}"
        else:
            masked_phone = profile.phone

    # 판매상품 / 찜한 상품 (찜 수, 채팅 수를 한 번에 계산 → N+1 쿼리 방지)
    my_products = Product.objects.filter(seller=user)
    # 주의: filter(wishlists__user=user) 후 Count("wishlists")를 하면
    # 내 찜 1개만 세어지므로, 상품 id 목록(서브쿼리)으로 걸러냅니다.
    wished_products = Product.objects.filter(
        id__in=Wishlist.objects.filter(user=user).values("product_id")
    )

    # 구매내역: 내가 구매자로 지정된 거래완료 상품
    purchased_products = Product.objects.filter(buyer=user)

    if tab == "wishlist":
        products = wished_products.select_related("seller")
    elif tab == "purchases":
        products = purchased_products.select_related("seller")
    else:
        products = my_products

    products = (
        products
        .annotate(
            wish_total=Count("wishlists", distinct=True),
            chat_total=Count("chat_rooms", distinct=True),
        )
        .order_by(*MYPAGE_SORT_OPTIONS[sort][1])
    )

    # 상점 통계
    my_stats = my_products.aggregate(
        total_views=Sum("view_count"),
    )

    stats = {
        "selling_count": my_products.count(),
        "wishlist_count": wished_products.count(),
        "received_wish_count": Wishlist.objects.filter(
            product__seller=user
        ).count(),
        "chat_count": ChatRoom.objects.filter(
            Q(seller=user) | Q(buyer=user)
        ).count(),
        "total_views": my_stats["total_views"] or 0,
        "post_count": CommunityPost.objects.filter(author=user).count(),
        "sold_count": my_products.filter(status=Product.STATUS_SOLD).count(),
        "purchase_count": purchased_products.count(),
    }

    manner = manner_info(user)

    # 받은 후기 탭
    received_reviews = []
    if tab == "reviews":
        received_reviews = (
            TradeReview.objects
            .filter(reviewee=user)
            .select_related("reviewer", "product")
        )

    # 구매내역 탭: 내가 아직 후기를 안 쓴 상품 표시용
    reviewed_product_ids = set(
        TradeReview.objects
        .filter(reviewer=user)
        .values_list("product_id", flat=True)
    )

    # 커뮤니티 '내 글' 탭
    my_posts = []
    if tab == "posts":
        my_posts = (
            CommunityPost.objects
            .filter(author=user)
            .annotate(
                like_total=Count("likes", distinct=True),
                comment_total=Count("comments", distinct=True),
            )
            .order_by("-created_at")
        )

    days_since_join = (timezone.now() - user.date_joined).days + 1

    return render(
        request,
        "market/mypage.html",
        {
            "profile": profile,
            "masked_phone": masked_phone,
            "products": products,
            "tab": tab,
            "sort": sort,
            "sort_options": [
                (key, label)
                for key, (label, _) in MYPAGE_SORT_OPTIONS.items()
            ],
            "stats": stats,
            "days_since_join": days_since_join,
            "my_posts": my_posts,
            "manner": manner,
            "received_reviews": received_reviews,
            "reviewed_product_ids": reviewed_product_ids,
        }
    )



# =========================================
# 현재 날씨 (기상청) - 화면의 JavaScript가 호출
# GET /api/weather/?lat=37.5&lon=127.0
# =========================================

def weather_api(request):

    try:
        lat = float(request.GET.get("lat", DEFAULT_LOCATION["lat"]))
        lon = float(request.GET.get("lon", DEFAULT_LOCATION["lon"]))
    except ValueError:
        return JsonResponse(
            {"ok": False, "error": "위치 값이 올바르지 않습니다."},
            status=400
        )

    # 기상청 격자는 한국 주변만 지원
    if not (32.5 <= lat <= 39.5 and 124.0 <= lon <= 132.5):
        return JsonResponse(
            {"ok": False, "error": "국내 위치에서만 날씨를 볼 수 있어요."},
            status=400
        )

    try:
        data = get_current_weather(lat, lon)
    except WeatherError as exc:
        return JsonResponse({"ok": False, "error": str(exc)}, status=503)

    return JsonResponse(data)


# =========================================
# 사주 + 오늘의 운세 (만세력 기준, 재미용)
# - 입력한 생년월일은 저장하지 않습니다.
# =========================================

def fortune(request):

    result = None
    today_result = None

    if request.method == "POST":

        form = FortuneForm(request.POST)

        if form.is_valid():

            birth_date = form.cleaned_data["birth_date"]
            birth_time = form.cleaned_data["birth_time"]

            result = saju_lib.calc_saju(birth_date, birth_time)

            today_result = saju_lib.today_fortune(
                result,
                birth_date,
                timezone.localdate(),
                form.cleaned_data["topic"],
            )

    else:

        initial = {"topic": "total"}

        # 로그인 사용자는 회원가입 때 입력한 생년월일을 미리 채움
        if request.user.is_authenticated:
            profile = Profile.objects.filter(user=request.user).first()
            if profile:
                initial["birth_date"] = profile.birth_date
            initial["name"] = request.user.first_name or request.user.username

        form = FortuneForm(initial=initial)

    return render(
        request,
        "market/fortune.html",
        {
            "form": form,
            "saju": result,
            "today": today_result,
            "name": form.cleaned_data.get("name") if result else "",
            "today_date": timezone.localdate(),
        }
    )



# =========================================
# 커뮤니티 (동네생활 게시판)
# =========================================

COMMUNITY_SORT_OPTIONS = {
    "latest": ("최신순", ["-created_at"]),
    "popular": ("공감순", ["-like_total", "-created_at"]),
    "comments": ("댓글순", ["-comment_total", "-created_at"]),
    "views": ("조회순", ["-view_count", "-created_at"]),
}


def community_list(request):

    category = request.GET.get("category", "")
    q = request.GET.get("q", "").strip()
    sort = request.GET.get("sort", "latest")

    valid_categories = dict(CommunityPost.CATEGORY_CHOICES)

    if category not in valid_categories:
        category = ""

    if sort not in COMMUNITY_SORT_OPTIONS:
        sort = "latest"

    posts = (
        CommunityPost.objects
        .select_related("author")
        .annotate(
            like_total=Count("likes", distinct=True),
            comment_total=Count("comments", distinct=True),
        )
    )

    if category:
        posts = posts.filter(category=category)

    if q:
        posts = posts.filter(
            Q(title__icontains=q)
            | Q(content__icontains=q)
            | Q(region__icontains=q)
        )

    posts = posts.order_by(*COMMUNITY_SORT_OPTIONS[sort][1])

    # 한 페이지에 10개씩
    page_obj = Paginator(posts, 10).get_page(request.GET.get("page"))

    # 오른쪽 '인기글' (최근 30일 공감 많은 순 5개)
    hot_posts = (
        CommunityPost.objects
        .filter(created_at__gte=timezone.now() - timedelta(days=30))
        .annotate(like_total=Count("likes", distinct=True))
        .order_by("-like_total", "-view_count", "-created_at")[:5]
    )

    return render(
        request,
        "market/community_list.html",
        {
            "page_obj": page_obj,
            "posts": page_obj.object_list,
            "category": category,
            "category_tabs": [
                (key, label, CommunityPost.CATEGORY_ICONS.get(key, "💬"))
                for key, label in CommunityPost.CATEGORY_CHOICES
            ],
            "q": q,
            "sort": sort,
            "sort_options": [
                (key, label)
                for key, (label, _) in COMMUNITY_SORT_OPTIONS.items()
            ],
            "hot_posts": hot_posts,
            "total_count": page_obj.paginator.count,
        }
    )


def community_detail(request, post_id):

    post = get_object_or_404(
        CommunityPost.objects.select_related("author"),
        id=post_id
    )

    # 조회수 증가 (동시 접속에도 안전)
    CommunityPost.objects.filter(id=post.id).update(
        view_count=F("view_count") + 1
    )
    post.refresh_from_db(fields=["view_count"])

    comments = post.comments.select_related("author")

    is_liked = (
        request.user.is_authenticated
        and post.likes.filter(user=request.user).exists()
    )

    return render(
        request,
        "market/community_detail.html",
        {
            "post": post,
            "comments": comments,
            "comment_form": CommunityCommentForm(),
            "like_count": post.likes.count(),
            "is_liked": is_liked,
        }
    )


@login_required
def community_create(request):

    if request.method == "POST":

        form = CommunityPostForm(request.POST, request.FILES)

        if form.is_valid():

            post = form.save(commit=False)
            post.author = request.user

            image = form.cleaned_data.get("image")

            upload_ok = True

            if image:
                upload_ok = save_product_image(
                    form,
                    post,
                    image,
                    request.user.id,
                    folder="community"
                )

            if upload_ok:
                post.save()

                return redirect(
                    "community_detail",
                    post_id=post.id
                )

    else:
        form = CommunityPostForm(
            initial={"category": request.GET.get("category") or "daily"}
        )

    return render(
        request,
        "market/community_form.html",
        {
            "form": form,
            "is_update": False,
        }
    )


@login_required
def community_update(request, post_id):

    post = get_object_or_404(
        CommunityPost,
        id=post_id
    )

    if post.author != request.user:
        raise PermissionDenied

    if request.method == "POST":

        form = CommunityPostForm(
            request.POST,
            request.FILES,
            instance=post
        )

        if form.is_valid():

            post = form.save(commit=False)

            image = form.cleaned_data.get("image")

            upload_ok = True

            if image:
                upload_ok = save_product_image(
                    form,
                    post,
                    image,
                    request.user.id,
                    folder="community"
                )

            if upload_ok:
                post.save()

                return redirect(
                    "community_detail",
                    post_id=post.id
                )

    else:
        form = CommunityPostForm(instance=post)

    return render(
        request,
        "market/community_form.html",
        {
            "form": form,
            "post": post,
            "is_update": True,
        }
    )


@login_required
def community_delete(request, post_id):

    post = get_object_or_404(
        CommunityPost,
        id=post_id
    )

    if post.author != request.user:
        raise PermissionDenied

    if request.method == "POST":

        post.delete()

        return redirect(
            "community_list"
        )

    return render(
        request,
        "market/community_delete.html",
        {
            "post": post
        }
    )


@login_required
def community_like_toggle(request, post_id):

    post = get_object_or_404(
        CommunityPost,
        id=post_id
    )

    if request.method == "POST":

        like, created = CommunityLike.objects.get_or_create(
            user=request.user,
            post=post
        )

        if not created:
            like.delete()

        # 화면의 JavaScript가 요청한 경우: 새로고침 없이 숫자만 갱신
        if request.headers.get("x-requested-with") == "XMLHttpRequest":
            return JsonResponse({
                "liked": created,
                "count": post.likes.count(),
            })

    return redirect(
        "community_detail",
        post_id=post.id
    )


@login_required
def community_comment_create(request, post_id):

    post = get_object_or_404(
        CommunityPost,
        id=post_id
    )

    if request.method == "POST":

        form = CommunityCommentForm(request.POST)

        if form.is_valid():

            comment = form.save(commit=False)
            comment.post = post
            comment.author = request.user
            comment.save()

        else:
            messages.error(
                request,
                form.errors.get("content", ["댓글을 다시 입력해 주세요."])[0]
            )

    return redirect(
        f"{reverse('community_detail', args=[post.id])}#comments"
    )


@login_required
def community_comment_delete(request, comment_id):

    comment = get_object_or_404(
        CommunityComment.objects.select_related("post"),
        id=comment_id
    )

    # 댓글 작성자 또는 글 작성자만 삭제 가능
    if request.user not in (comment.author, comment.post.author):
        raise PermissionDenied

    post_id = comment.post_id

    if request.method == "POST":
        comment.delete()

    return redirect(
        f"{reverse('community_detail', args=[post_id])}#comments"
    )



# =========================================
# 거래 상태 변경 / 구매자 선택 / 거래 후기
# =========================================

@login_required
def product_status(request, product_id):
    """판매중 ↔ 예약중 변경. 거래완료는 구매자 선택 화면으로 이동"""

    product = get_object_or_404(
        Product,
        id=product_id
    )

    if product.seller != request.user:
        raise PermissionDenied

    if request.method != "POST":
        return redirect("product_detail", product_id=product.id)

    status = request.POST.get("status")

    if status == Product.STATUS_SOLD:
        return redirect("product_sold", product_id=product.id)

    if status not in (Product.STATUS_SELLING, Product.STATUS_RESERVED):
        return redirect("product_detail", product_id=product.id)

    # 이미 후기가 오간 거래는 되돌릴 수 없음 (매너온도 보호)
    if product.is_sold and product.reviews.exists():
        messages.error(
            request,
            "이미 후기가 작성된 거래는 상태를 되돌릴 수 없어요."
        )
        return redirect("product_detail", product_id=product.id)

    product.status = status
    product.buyer = None
    product.sold_at = None
    product.save(update_fields=["status", "buyer", "sold_at", "updated_at"])

    messages.success(
        request,
        f"'{product.get_status_display()}'(으)로 변경했어요."
    )

    return redirect("product_detail", product_id=product.id)


@login_required
def product_sold(request, product_id):
    """거래완료 처리: 이 상품으로 채팅한 사람 중 구매자 선택"""

    product = get_object_or_404(
        Product,
        id=product_id
    )

    if product.seller != request.user:
        raise PermissionDenied

    if product.is_sold and product.reviews.exists():
        messages.error(request, "이미 후기가 작성된 거래입니다.")
        return redirect("product_detail", product_id=product.id)

    # 이 상품에 채팅을 건 사람들 (최근 대화 순)
    rooms = (
        ChatRoom.objects
        .filter(product=product)
        .select_related("buyer")
        .annotate(message_total=Count("messages"))
        .order_by("-created_at")
    )

    candidates = {room.buyer_id: room.buyer for room in rooms}

    if request.method == "POST":

        buyer_id = request.POST.get("buyer", "")

        if buyer_id and buyer_id.isdigit() and int(buyer_id) in candidates:
            buyer = candidates[int(buyer_id)]
        elif buyer_id == "none":
            buyer = None
        else:
            messages.error(request, "구매자를 선택해 주세요.")
            return redirect("product_sold", product_id=product.id)

        product.status = Product.STATUS_SOLD
        product.buyer = buyer
        product.sold_at = timezone.now()
        product.save(update_fields=["status", "buyer", "sold_at", "updated_at"])

        if buyer:
            messages.success(
                request,
                f"거래완료! {buyer.username}님에게 거래 후기를 남겨 주세요."
            )
            return redirect("review_create", product_id=product.id)

        messages.success(request, "거래완료로 변경했어요.")
        return redirect("product_detail", product_id=product.id)

    return render(
        request,
        "market/product_sold.html",
        {
            "product": product,
            "rooms": rooms,
        }
    )


@login_required
def review_create(request, product_id):
    """거래 후기 작성: 판매자 → 구매자, 구매자 → 판매자"""

    product = get_object_or_404(
        Product.objects.select_related("seller", "buyer"),
        id=product_id
    )

    # 거래완료 + 구매자가 있는 거래의 당사자만 작성 가능
    if not (product.is_sold and product.buyer_id):
        messages.error(request, "거래완료된 상품만 후기를 남길 수 있어요.")
        return redirect("product_detail", product_id=product.id)

    if request.user.id == product.seller_id:
        reviewee = product.buyer
    elif request.user.id == product.buyer_id:
        reviewee = product.seller
    else:
        raise PermissionDenied

    if TradeReview.objects.filter(product=product, reviewer=request.user).exists():
        messages.info(request, "이미 후기를 남긴 거래예요.")
        return redirect("product_detail", product_id=product.id)

    if request.method == "POST":

        form = TradeReviewForm(request.POST)

        if form.is_valid():

            review = form.save(commit=False)
            review.product = product
            review.reviewer = request.user
            review.reviewee = reviewee
            review.save()

            messages.success(
                request,
                f"{reviewee.username}님에게 후기를 보냈어요. 매너온도에 반영됩니다 🌡️"
            )

            return redirect("product_detail", product_id=product.id)

    else:
        form = TradeReviewForm()

    return render(
        request,
        "market/review_form.html",
        {
            "form": form,
            "product": product,
            "reviewee": reviewee,
            "reviewee_manner": manner_info(reviewee),
            "is_seller": request.user.id == product.seller_id,
        }
    )
