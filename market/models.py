from django.db import models
from django.contrib.auth.models import User

# Create your models here.
class Profile(models.Model):

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="profile"
    )

    birth_date = models.DateField(
        verbose_name="생년월일"
    )

    phone = models.CharField(
        max_length=20,
        unique=True,
        verbose_name="휴대폰번호"
    )

    def __str__(self):
        return self.user.username


class Product(models.Model):

    seller = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="products"
    )

    title = models.CharField(
        max_length=100
    )

    content = models.TextField()

    image_url = models.URLField(
        blank=True,
        null=True
    )

    region = models.CharField(
        max_length=100
    )

    # 카테고리 (market/categories.py 목록 사용)
    # 기존 상품은 빈 값("") = 미분류
    category = models.CharField(
        max_length=30,
        blank=True,
        default="",
        db_index=True,
        verbose_name="카테고리"
    )

    subcategory = models.CharField(
        max_length=30,
        blank=True,
        default="",
        verbose_name="세부 카테고리"
    )

    price = models.PositiveIntegerField()

    negotiable = models.BooleanField(
        default=False
    )

    view_count = models.PositiveIntegerField(
        default=0
    )

    # 거래 상태 (기존 상품은 모두 '판매중')
    STATUS_SELLING = "selling"
    STATUS_RESERVED = "reserved"
    STATUS_SOLD = "sold"

    STATUS_CHOICES = [
        (STATUS_SELLING, "판매중"),
        (STATUS_RESERVED, "예약중"),
        (STATUS_SOLD, "거래완료"),
    ]

    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default=STATUS_SELLING,
        db_index=True
    )

    # 거래완료 시 구매자 (채팅 밖에서 거래했으면 비어 있음)
    buyer = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="purchases"
    )

    sold_at = models.DateTimeField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title

    @property
    def is_sold(self):
        return self.status == self.STATUS_SOLD

    @property
    def wish_count(self):
        return self.wishlists.count()

    @property
    def chat_count(self):
        return self.chat_rooms.count()


class Wishlist(models.Model):

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="wishlists"
    )

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="wishlists"
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "product"],
                name="unique_user_product_wishlist"
            )
        ]

    def __str__(self):
        return f"{self.user.username} - {self.product.title}"


class ChatRoom(models.Model):

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="chat_rooms"
    )

    seller = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="selling_chat_rooms"
    )

    buyer = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="buying_chat_rooms"
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["product", "buyer"],
                name="unique_product_buyer_chatroom"
            )
        ]

    def __str__(self):
        return f"{self.product.title} / {self.seller.username} - {self.buyer.username}"


class ChatMessage(models.Model):

    room = models.ForeignKey(
        ChatRoom,
        on_delete=models.CASCADE,
        related_name="messages"
    )

    sender = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="chat_messages"
    )

    content = models.TextField()

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.sender.username}: {self.content[:20]}"

# =========================================
# 커뮤니티 (동네생활 게시판)
# =========================================

class CommunityPost(models.Model):

    CATEGORY_CHOICES = [
        ("daily", "일상"),
        ("question", "동네질문"),
        ("food", "동네맛집"),
        ("together", "같이해요"),
        ("lost", "분실/실종"),
        ("review", "거래후기"),
    ]

    CATEGORY_ICONS = {
        "daily": "☕",
        "question": "🙋",
        "food": "🍜",
        "together": "🤝",
        "lost": "🔍",
        "review": "⭐",
    }

    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="community_posts"
    )

    category = models.CharField(
        max_length=20,
        choices=CATEGORY_CHOICES,
        default="daily",
        db_index=True
    )

    title = models.CharField(
        max_length=100
    )

    content = models.TextField()

    image_url = models.URLField(
        blank=True,
        null=True
    )

    region = models.CharField(
        max_length=100,
        blank=True,
        default=""
    )

    view_count = models.PositiveIntegerField(
        default=0
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title

    @property
    def category_icon(self):
        return self.CATEGORY_ICONS.get(self.category, "💬")


class CommunityComment(models.Model):

    post = models.ForeignKey(
        CommunityPost,
        on_delete=models.CASCADE,
        related_name="comments"
    )

    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="community_comments"
    )

    content = models.TextField()

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.author.username}: {self.content[:20]}"


class CommunityLike(models.Model):

    post = models.ForeignKey(
        CommunityPost,
        on_delete=models.CASCADE,
        related_name="likes"
    )

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="community_likes"
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "post"],
                name="unique_user_community_like"
            )
        ]

    def __str__(self):
        return f"{self.user.username} ♥ {self.post.title}"



# =========================================
# 거래 후기 (매너온도의 근거)
# =========================================

class TradeReview(models.Model):

    RATING_BEST = "best"
    RATING_GOOD = "good"
    RATING_BAD = "bad"

    RATING_CHOICES = [
        (RATING_BEST, "최고예요"),
        (RATING_GOOD, "좋아요"),
        (RATING_BAD, "별로예요"),
    ]

    RATING_EMOJI = {
        RATING_BEST: "😍",
        RATING_GOOD: "😊",
        RATING_BAD: "😥",
    }

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="reviews"
    )

    reviewer = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="reviews_written"
    )

    reviewee = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="reviews_received"
    )

    rating = models.CharField(
        max_length=10,
        choices=RATING_CHOICES
    )

    # 선택한 매너 항목 (쉼표로 구분된 코드)
    tags = models.CharField(
        max_length=300,
        blank=True,
        default=""
    )

    comment = models.TextField(
        blank=True,
        default=""
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["product", "reviewer"],
                name="unique_review_per_product_reviewer"
            )
        ]

    def __str__(self):
        return f"{self.reviewer.username} → {self.reviewee.username} ({self.rating})"

    @property
    def rating_emoji(self):
        return self.RATING_EMOJI.get(self.rating, "🙂")

    @property
    def tag_labels(self):
        from .manner import TAG_LABELS
        return [
            TAG_LABELS[code]
            for code in self.tags.split(",")
            if code in TAG_LABELS
        ]

    @property
    def reviewer_role(self):
        """후기를 쓴 사람이 이 거래에서 판매자인지 구매자인지"""
        return "판매자" if self.reviewer_id == self.product.seller_id else "구매자"
