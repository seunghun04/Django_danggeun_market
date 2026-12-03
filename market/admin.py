from django.contrib import admin

from .models import (
    Profile,
    Product,
    Wishlist,
    ChatRoom,
    ChatMessage,
    CommunityPost,
    CommunityComment,
    CommunityLike,
    TradeReview,
)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):

    list_display = [
        "id",
        "title",
        "seller",
        "region",
        "category",
        "status",
        "price",
        "negotiable",
        "view_count",
        "created_at",
    ]

    search_fields = [
        "title",
        "content",
        "seller__username",
        "region",
    ]

    list_filter = [
        "status",
        "category",
        "negotiable",
        "region",
        "created_at",
    ]


admin.site.register(Profile)
admin.site.register(Wishlist)
admin.site.register(ChatRoom)
admin.site.register(ChatMessage)

# Register your models here.



# 커뮤니티
@admin.register(CommunityPost)
class CommunityPostAdmin(admin.ModelAdmin):

    list_display = [
        "id",
        "title",
        "category",
        "author",
        "view_count",
        "created_at",
    ]

    search_fields = [
        "title",
        "content",
        "author__username",
    ]

    list_filter = [
        "category",
        "created_at",
    ]


admin.site.register(CommunityComment)
admin.site.register(CommunityLike)



# 거래 후기
@admin.register(TradeReview)
class TradeReviewAdmin(admin.ModelAdmin):

    list_display = [
        "id",
        "product",
        "reviewer",
        "reviewee",
        "rating",
        "created_at",
    ]

    list_filter = [
        "rating",
        "created_at",
    ]
