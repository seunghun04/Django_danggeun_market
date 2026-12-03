from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm

from .models import Profile


class SignUpForm(UserCreationForm):

    name = forms.CharField(
        max_length=100,
        label="이름"
    )

    birth_date = forms.DateField(
        label="생년월일",
        widget=forms.DateInput(
            attrs={
                "type": "date"
            }
        )
    )

    phone = forms.CharField(
        max_length=20,
        label="휴대폰번호"
    )

    class Meta:

        model = User

        fields = [
            "username",
            "name",
            "birth_date",
            "phone",
            "password1",
            "password2",
        ]


    def clean_username(self):

        username = self.cleaned_data.get(
            "username"
        )

        if User.objects.filter(
            username=username
        ).exists():

            raise forms.ValidationError(
                "이미 사용 중인 아이디입니다."
            )

        return username


    def clean_phone(self):

        phone = self.cleaned_data.get(
            "phone"
        )

        if Profile.objects.filter(
            phone=phone
        ).exists():

            raise forms.ValidationError(
                "이미 사용 중인 휴대폰번호입니다."
            )

        return phone


    def save(self, commit=True):

        user = super().save(
            commit=False
        )

        user.first_name = self.cleaned_data[
            "name"
        ]

        if commit:

            user.save()

            Profile.objects.create(
                user=user,
                birth_date=self.cleaned_data[
                    "birth_date"
                ],
                phone=self.cleaned_data[
                    "phone"
                ]
            )

        return user


from django.conf import settings
from .models import Product
from .categories import CHOICE_SEPARATOR, get_form_choices, is_valid_category


class ProductForm(forms.ModelForm):

    # "대분류|소분류" 형식으로 선택 → 저장할 때 두 칸으로 나눠 저장
    category_choice = forms.ChoiceField(
        choices=get_form_choices,
        label="카테고리"
    )

    image = forms.ImageField(
        required=False,
        label="상품 사진"
    )

    class Meta:
        model = Product

        fields = [
            "title",
            "category_choice",
            "content",
            "region",
            "price",
            "negotiable",
            "image",
        ]

        labels = {
            "title": "제목",
            "content": "본문내용",
            "region": "판매 지역",
            "price": "판매 가격",
            "negotiable": "네고 가능",
        }

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        # 수정 화면: 기존 카테고리를 선택된 상태로 표시
        if self.instance.pk and self.instance.category:
            self.initial["category_choice"] = (
                f"{self.instance.category}"
                f"{CHOICE_SEPARATOR}"
                f"{self.instance.subcategory}"
            )

    def clean_category_choice(self):

        value = self.cleaned_data.get("category_choice", "")

        category, _, subcategory = value.partition(CHOICE_SEPARATOR)

        if not is_valid_category(category, subcategory):
            raise forms.ValidationError("올바른 카테고리를 선택해 주세요.")

        return value

    def save(self, commit=True):

        product = super().save(commit=False)

        category, _, subcategory = self.cleaned_data[
            "category_choice"
        ].partition(CHOICE_SEPARATOR)

        product.category = category
        product.subcategory = subcategory

        if commit:
            product.save()

        return product

    def clean_image(self):

        image = self.cleaned_data.get("image")

        max_size = getattr(
            settings,
            "MAX_PRODUCT_IMAGE_SIZE",
            10 * 1024 * 1024
        )

        if image and image.size > max_size:
            raise forms.ValidationError(
                f"사진은 {max_size // (1024 * 1024)}MB 이하만 올릴 수 있습니다."
            )

        return image

# =========================================
# 사주 / 오늘의 운세 질문 폼 (DB에 저장하지 않음)
# =========================================

import datetime as _dt


class FortuneForm(forms.Form):

    TOPIC_CHOICES = [
        ("total", "🔮 전체 운세"),
        ("money", "💰 재물운"),
        ("deal", "🤝 거래운"),
        ("love", "💕 애정운"),
        ("work", "📚 일·학업운"),
        ("health", "💪 건강운"),
    ]

    name = forms.CharField(
        max_length=20,
        required=False,
        label="이름 (선택)",
        widget=forms.TextInput(attrs={"placeholder": "예: 폴리"})
    )

    birth_date = forms.DateField(
        label="생년월일 (양력)",
        widget=forms.DateInput(attrs={"type": "date"})
    )

    birth_time = forms.TimeField(
        required=False,
        label="태어난 시간 (모르면 비워두세요)",
        widget=forms.TimeInput(attrs={"type": "time"})
    )

    topic = forms.ChoiceField(
        choices=TOPIC_CHOICES,
        initial="total",
        label="오늘 가장 궁금한 것",
        widget=forms.RadioSelect
    )

    def clean_birth_date(self):

        value = self.cleaned_data["birth_date"]

        if value < _dt.date(1920, 1, 1) or value > _dt.date.today():
            raise forms.ValidationError("1920년 이후, 오늘 이전 날짜를 입력해 주세요.")

        return value


# =========================================
# 커뮤니티 (동네생활) 글 / 댓글
# =========================================

from .models import CommunityPost, CommunityComment


class CommunityPostForm(forms.ModelForm):

    image = forms.ImageField(
        required=False,
        label="사진 (선택)"
    )

    class Meta:
        model = CommunityPost
        fields = [
            "category",
            "title",
            "content",
            "region",
            "image",
        ]
        labels = {
            "category": "주제",
            "title": "제목",
            "content": "내용",
            "region": "동네 (선택)",
        }
        widgets = {
            "category": forms.RadioSelect,
            "title": forms.TextInput(attrs={
                "placeholder": "제목을 입력해 주세요",
                "maxlength": 100,
            }),
            "content": forms.Textarea(attrs={
                "rows": 9,
                "placeholder": "우리 동네 이웃과 나누고 싶은 이야기를 적어 주세요.",
            }),
            "region": forms.TextInput(attrs={
                "placeholder": "예: 구로구 고척동",
            }),
        }

    def clean_image(self):

        image = self.cleaned_data.get("image")

        max_size = getattr(
            settings,
            "MAX_PRODUCT_IMAGE_SIZE",
            10 * 1024 * 1024
        )

        if image and image.size > max_size:
            raise forms.ValidationError(
                f"사진은 {max_size // (1024 * 1024)}MB 이하만 올릴 수 있습니다."
            )

        return image


class CommunityCommentForm(forms.ModelForm):

    class Meta:
        model = CommunityComment
        fields = ["content"]
        labels = {"content": ""}
        widgets = {
            "content": forms.Textarea(attrs={
                "rows": 2,
                "maxlength": 500,
                "placeholder": "따뜻한 댓글을 남겨 주세요 (최대 500자)",
            }),
        }

    def clean_content(self):

        content = self.cleaned_data["content"].strip()

        if not content:
            raise forms.ValidationError("댓글 내용을 입력해 주세요.")

        if len(content) > 500:
            raise forms.ValidationError("댓글은 500자까지 쓸 수 있습니다.")

        return content


# =========================================
# 거래 후기 (매너 평가)
# =========================================

from .models import TradeReview
from .manner import GOOD_TAGS, BAD_TAGS, GOOD_CODES, BAD_CODES


class TradeReviewForm(forms.ModelForm):

    # 빈 선택지("---------") 없이 3가지만 보이도록 직접 선언
    rating = forms.ChoiceField(
        choices=TradeReview.RATING_CHOICES,
        widget=forms.RadioSelect,
        label="거래는 어떠셨나요?"
    )

    good_tags = forms.MultipleChoiceField(
        choices=GOOD_TAGS,
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label="어떤 점이 좋았나요?"
    )

    bad_tags = forms.MultipleChoiceField(
        choices=BAD_TAGS,
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label="어떤 점이 아쉬웠나요?"
    )

    class Meta:
        model = TradeReview
        fields = ["rating", "comment"]
        labels = {
            "comment": "따뜻한 한마디 (선택)",
        }
        widgets = {
            "comment": forms.Textarea(attrs={
                "rows": 3,
                "maxlength": 300,
                "placeholder": "예: 친절하게 거래해 주셔서 감사합니다!",
            }),
        }

    def clean_comment(self):

        comment = self.cleaned_data.get("comment", "").strip()

        if len(comment) > 300:
            raise forms.ValidationError("후기는 300자까지 쓸 수 있습니다.")

        return comment

    def clean(self):

        cleaned = super().clean()
        rating = cleaned.get("rating")

        # '별로예요'면 아쉬운 점만, 그 외에는 좋은 점만 저장
        if rating == TradeReview.RATING_BAD:
            codes = [c for c in cleaned.get("bad_tags", []) if c in BAD_CODES]
        else:
            codes = [c for c in cleaned.get("good_tags", []) if c in GOOD_CODES]

        cleaned["tag_codes"] = ",".join(codes)

        return cleaned

    def save(self, commit=True):

        review = super().save(commit=False)
        review.tags = self.cleaned_data.get("tag_codes", "")

        if commit:
            review.save()

        return review
