import re
from urllib.error import URLError
from urllib.parse import parse_qs, urlparse
from pytubefix import YouTube
from pytubefix.exceptions import PytubeFixError

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import PasswordResetView, PasswordResetDoneView, PasswordResetConfirmView, PasswordResetCompleteView
from django.shortcuts import redirect, render

from .forms import EmailLoginForm, SignUpForm, SubmissionForm
from .models import Category, Video


def home(request):
    return render(request, "core/home.html", {
        "categories": Category.objects.all(),
        "recent_videos": Video.objects.select_related("category", "submitted_by")[:10],
    })


def explore(request):
    videos = Video.objects.select_related("category", "submitted_by").all()
    query = request.GET.get("q", "").strip()
    category_id = request.GET.get("category", "").strip()
    skill = request.GET.get("level", "").strip()
    language = request.GET.get("language", "").strip()
    sort = request.GET.get("sort", "newest")

    if query:
        videos = videos.filter(title__icontains=query)
    if category_id:
        videos = videos.filter(category_id=category_id)
    if skill:
        videos = videos.filter(skill_level=skill)
    if language:
        videos = videos.filter(language=language)
    videos = videos.order_by("submitted_at" if sort == "oldest" else "-submitted_at")

    return render(request, "core/explore.html", {
        "videos": videos,
        "categories": Category.objects.all(),
        "languages": Video.LANGUAGE_CHOICES,
        "levels": ["Beginner", "Intermediate", "Advanced"],
        "query": query,
        "selected_category": category_id,
        "selected_level": skill,
        "selected_language": language,
        "sort": sort,
    })


def about(request):
    with open(settings.BASE_DIR / "static/files/missions.txt", encoding="utf-8") as mission_file:
        mission = mission_file.read().strip()
    with open(settings.BASE_DIR / "static/files/bio.txt", encoding="utf-8") as bio_file:
        bio = bio_file.read().strip()
    return render(request, "core/about.html", {"mission": mission, "bio": bio})


def extract_youtube_id(value):
    value = value.strip()
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", value):
        return value
    parsed = urlparse(value)
    hostname = (parsed.hostname or "").lower().replace("www.", "")
    video_id = None
    if hostname == "youtu.be":
        video_id = parsed.path.strip("/").split("/")[0]
    elif hostname in {"youtube.com", "m.youtube.com"}:
        if parsed.path == "/watch":
            video_id = parse_qs(parsed.query).get("v", [None])[0]
        elif parsed.path.startswith("/embed/") or parsed.path.startswith("/shorts/"):
            video_id = parsed.path.rstrip("/").split("/")[-1]
    if video_id and re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
        return video_id
    return None


def fetch_youtube_metadata(video_id):
    try:
        video = YouTube(f"https://www.youtube.com/watch?v={video_id}")
        title = video.title
        channel = video.author
        thumbnail = video.thumbnail_url
    except (PytubeFixError, URLError, TimeoutError):
        return None, "This YouTube video could not be retrieved. It may be unavailable, private, or YouTube may be temporarily unreachable."
    if not title or not channel or not thumbnail:
        return None, "Some video metadata is missing."
    return {"youtube_id": video_id, "title": title, "channel_name": channel, "thumbnail_url": thumbnail}, None


@login_required
def submit(request):
    metadata = request.session.get("youtube_metadata")
    form = SubmissionForm(request.POST or None)
    metadata_error = None

    if request.method == "POST" and "retrieve" in request.POST:
        video_id = extract_youtube_id(request.POST.get("youtube_input", ""))
        if not video_id:
            metadata_error = "Enter a valid YouTube URL or 11-character video ID."
            request.session.pop("youtube_metadata", None)
        else:
            metadata, metadata_error = fetch_youtube_metadata(video_id)
            if metadata:
                request.session["youtube_metadata"] = metadata
            else:
                request.session.pop("youtube_metadata", None)
        metadata = request.session.get("youtube_metadata")
    elif request.method == "POST" and "submit" in request.POST:
        if not metadata:
            messages.error(request, "Retrieve a valid YouTube video before submitting.")
        elif form.is_valid():
            if Video.objects.filter(youtube_id=metadata["youtube_id"]).exists():
                messages.error(request, "This video has already been submitted.")
            else:
                video = form.save(commit=False)
                video.youtube_id = metadata["youtube_id"]
                video.youtube_url = f"https://www.youtube.com/watch?v={metadata['youtube_id']}"
                video.title = metadata["title"]
                video.channel_name = metadata["channel_name"]
                video.thumbnail_url = metadata["thumbnail_url"]
                video.submitted_by = request.user
                video.save()
                request.session.pop("youtube_metadata", None)
                messages.success(request, "Your video was submitted successfully.")
                return redirect("explore")
        else:
            messages.error(request, "Please complete all required submission fields.")

    return render(request, "core/submit.html", {"form": form, "metadata": metadata, "metadata_error": metadata_error})


def signup(request):
    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Welcome to the Dance Family!")
            return redirect(request.GET.get("next") or "home")
    else:
        form = SignUpForm()
    return render(request, "core/signup.html", {"form": form})


def login_view(request):
    if request.method == "POST":
        form = EmailLoginForm(request, data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            return redirect(request.GET.get("next") or "home")
    else:
        form = EmailLoginForm(request)
    return render(request, "core/login.html", {"form": form})


class CustomPasswordResetView(PasswordResetView):
    template_name = "core/password_reset.html"
    email_template_name = "core/password_reset_email.txt"
    subject_template_name = "core/password_reset_subject.txt"
    success_url = "/password-reset/done/"


class CustomPasswordResetDoneView(PasswordResetDoneView):
    template_name = "core/password_reset_done.html"


class CustomPasswordResetConfirmView(PasswordResetConfirmView):
    template_name = "core/password_reset_confirm.html"
    success_url = "/password-reset/complete/"


class CustomPasswordResetCompleteView(PasswordResetCompleteView):
    template_name = "core/password_reset_complete.html"
