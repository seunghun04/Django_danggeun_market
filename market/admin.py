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
)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):

    list_display = [
        "id",
        "title",
        "seller",
        "region",
        "category",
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
