from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, preferred_name="", **extra_fields):
        if not email:
            raise ValueError("An email address is required.")
        email = self.normalize_email(email)
        user = self.model(email=email, preferred_name=preferred_name, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("preferred_name", "Administrator")
        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    username = None
    email = models.EmailField(unique=True)
    preferred_name = models.CharField(max_length=100)
    date_joined = models.DateTimeField(auto_now_add=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []
    objects = UserManager()

    def __str__(self):
        return self.preferred_name or self.email


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    image = models.CharField(max_length=255, blank=True)
    description = models.TextField(blank=True)

    class Meta:
        verbose_name_plural = "categories"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Video(models.Model):
    SKILL_CHOICES = [
        ("Beginner", "Beginner"),
        ("Intermediate", "Intermediate"),
        ("Advanced", "Advanced"),
    ]
    LANGUAGE_CHOICES = [
        ("English", "English"),
        ("Spanish", "Spanish"),
        ("French", "French"),
        ("Korean", "Korean"),
        ("Japanese", "Japanese"),
        ("Portuguese", "Portuguese"),
    ]

    youtube_id = models.CharField(max_length=20, unique=True)
    youtube_url = models.URLField()
    title = models.CharField(max_length=300)
    channel_name = models.CharField(max_length=200)
    thumbnail_url = models.URLField()
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="videos")
    skill_level = models.CharField(max_length=20, choices=SKILL_CHOICES)
    language = models.CharField(max_length=30, choices=LANGUAGE_CHOICES)
    submitted_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name="videos")
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-submitted_at"]

    @property
    def youtube_link(self):
        return f"https://www.youtube.com/watch?v={self.youtube_id}"

    def __str__(self):
        return self.title

# Create your models here.
