
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import CommentForm, PostForm, ProfileForm
from .models import Category, Comment, Post

User = get_user_model()


def published_posts():
    """Получение опубликованных записей."""
    return Post.objects.filter(
        is_published=True,
        pub_date__lte=timezone.now(),
        category__is_published=True
    )


def paginate_posts(request, posts):
    """Разбиение публикаций на страницы."""
    paginator = Paginator(posts, 10)
    page_number = request.GET.get('page')
    return paginator.get_page(page_number)


def index(request):
    """Главная страница."""
    posts = published_posts().annotate(
        comment_count=Count('comments')
    ).order_by('-pub_date')

    return render(request, 'blog/index.html', {
        'page_obj': paginate_posts(request, posts)
    })


def post_detail(request, id):
    """Страница отдельной публикации."""
    post = get_object_or_404(Post, id=id)

    if request.user != post.author:
        post = get_object_or_404(published_posts(), id=id)

    comments = post.comments.select_related('author')

    return render(request, 'blog/detail.html', {
        'post': post,
        'comments': comments,
        'form': CommentForm()
    })


def category_posts(request, category_slug):
    """Страница категории."""
    category = get_object_or_404(
        Category,
        slug=category_slug,
        is_published=True
    )

    posts = published_posts().filter(
        category=category
    ).annotate(
        comment_count=Count('comments')
    ).order_by('-pub_date')

    return render(request, 'blog/category.html', {
        'category': category,
        'page_obj': paginate_posts(request, posts)
    })


def profile(request, username):
    """Страница пользователя."""
    profile_user = get_object_or_404(
        User,
        username=username
    )

    if request.user == profile_user:
        posts = Post.objects.filter(author=profile_user)
    else:
        posts = published_posts().filter(author=profile_user)

    posts = posts.annotate(
        comment_count=Count('comments')
    ).order_by('-pub_date')

    return render(request, 'blog/profile.html', {
        'profile': profile_user,
        'page_obj': paginate_posts(request, posts)
    })


@login_required
def create_post(request):
    """Создание публикации."""
    form = PostForm(
        request.POST if request.method == 'POST' else None,
        request.FILES if request.method == 'POST' else None
    )

    if form.is_valid():
        post = form.save(commit=False)
        post.author = request.user
        post.save()

        return redirect(
            'blog:profile',
            username=request.user.username
        )

    return render(request, 'blog/create.html', {
        'form': form
    })


@login_required
def edit_post(request, post_id):
    """Редактирование публикации."""
    post = get_object_or_404(Post, id=post_id)

    if request.user != post.author:
        return redirect('blog:post_detail', id=post_id)

    form = PostForm(
        request.POST if request.method == 'POST' else None,
        request.FILES if request.method == 'POST' else None,
        instance=post
    )

    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', id=post_id)

    return render(request, 'blog/create.html', {
        'form': form
    })


@login_required
def delete_post(request, post_id):
    """Удаление публикации."""
    post = get_object_or_404(Post, id=post_id)

    if request.user != post.author:
        return redirect('blog:post_detail', id=post_id)

    if request.method == 'POST':
        post.delete()
        return redirect(
            'blog:profile',
            username=request.user.username
        )

    form = PostForm(instance=post)

    return render(request, 'blog/create.html', {
        'form': form
    })


@login_required
def add_comment(request, post_id):
    """Добавление комментария."""
    post = get_object_or_404(Post, id=post_id)

    if request.user != post.author:
        post = get_object_or_404(
            published_posts(),
            id=post_id
        )

    if request.method == 'POST':
        form = CommentForm(request.POST)

        if form.is_valid():
            comment = form.save(commit=False)
            comment.author = request.user
            comment.post = post
            comment.save()
        else:
            return render(request, 'blog/detail.html', {
                'post': post,
                'comments': post.comments.select_related('author'),
                'form': form
            })

    return redirect('blog:post_detail', id=post_id)


@login_required
def edit_comment(request, post_id, comment_id):
    """Редактирование комментария."""
    comment = get_object_or_404(
        Comment,
        id=comment_id,
        post_id=post_id
    )

    if request.user != comment.author:
        return redirect('blog:post_detail', id=post_id)

    form = CommentForm(
        request.POST if request.method == 'POST' else None,
        instance=comment
    )

    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', id=post_id)

    return render(request, 'blog/comment.html', {
        'form': form,
        'comment': comment
    })


@login_required
def delete_comment(request, post_id, comment_id):
    """Удаление комментария."""
    comment = get_object_or_404(
        Comment,
        id=comment_id,
        post_id=post_id
    )

    if request.user != comment.author:
        return redirect('blog:post_detail', id=post_id)

    if request.method == 'POST':
        comment.delete()
        return redirect('blog:post_detail', id=post_id)

    return render(request, 'blog/comment.html', {
        'comment': comment
    })


@login_required
def edit_profile(request):
    """Редактирование профиля пользователя."""
    form = ProfileForm(
        request.POST if request.method == 'POST' else None,
        instance=request.user
    )

    if form.is_valid():
        form.save()
        return redirect(
            'blog:profile',
            username=request.user.username
        )

    return render(request, 'blog/user.html', {
        'form': form
    })
