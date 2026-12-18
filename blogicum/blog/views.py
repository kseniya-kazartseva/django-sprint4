from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.timezone import now

from core.constants import POSTS_BY_PAGE
from .forms import CommentForm, PostForm, UserForm
from .models import Category, Comment, Post

User = get_user_model()


def select_posts(posts):
    return posts.select_related(
        'author', 'category', 'location'
    ).annotate(
        comment_count=Count('comments')
    ).order_by('-pub_date')


def filtered_select_posts(posts):
    return select_posts(posts).filter(
        is_published=True,
        pub_date__lte=now(),
        category__is_published=True,
    )


def get_page_obj(request, posts):
    paginator = Paginator(posts, POSTS_BY_PAGE)
    page_number = request.GET.get('page')
    return paginator.get_page(page_number)


def get_visible_post(request, post_id):
    post = get_object_or_404(
        select_posts(Post.objects),
        pk=post_id,
    )
    if request.user != post.author:
        post = get_object_or_404(
            filtered_select_posts(Post.objects),
            pk=post_id,
        )
    return post


def index(request):
    posts = filtered_select_posts(Post.objects)
    context = {
        'page_obj': get_page_obj(request, posts),
    }
    return render(request, 'blog/index.html', context)


def post_detail(request, post_id):
    post = get_visible_post(request, post_id)
    context = {
        'post': post,
        'form': CommentForm(),
        'comments': post.comments.select_related('author'),
    }
    return render(request, 'blog/detail.html', context)


def category_posts(request, category_slug):
    category = get_object_or_404(
        Category,
        slug=category_slug,
        is_published=True,
    )
    posts = filtered_select_posts(category.posts)
    context = {
        'category': category,
        'page_obj': get_page_obj(request, posts),
    }
    return render(request, 'blog/category.html', context)


def profile(request, username):
    user_profile = get_object_or_404(
        User,
        username=username,
    )

    if request.user == user_profile:
        posts = select_posts(user_profile.posts)
    else:
        posts = filtered_select_posts(user_profile.posts)

    context = {
        'profile': user_profile,
        'page_obj': get_page_obj(request, posts),
    }
    return render(request, 'blog/profile.html', context)


@login_required
def edit_profile(request):
    form = UserForm(
        request.POST or None,
        instance=request.user,
    )

    if form.is_valid():
        user = form.save()
        return redirect(
            'blog:profile',
            username=user.username,
        )

    return render(request, 'blog/user.html', {'form': form})


@login_required
def create_post(request):
    form = PostForm(
        request.POST or None,
        files=request.FILES or None,
    )

    if form.is_valid():
        post = form.save(commit=False)
        post.author = request.user
        post.save()
        return redirect(
            'blog:profile',
            username=request.user.username,
        )

    return render(request, 'blog/create.html', {'form': form})


def edit_post(request, post_id):
    post = get_object_or_404(Post, pk=post_id)

    if request.user != post.author:
        return redirect(
            'blog:post_detail',
            post_id=post_id,
        )

    form = PostForm(
        request.POST or None,
        files=request.FILES or None,
        instance=post,
    )

    if form.is_valid():
        form.save()
        return redirect(
            'blog:post_detail',
            post_id=post_id,
        )

    return render(request, 'blog/create.html', {'form': form})


@login_required
def add_comment(request, post_id):
    post = get_visible_post(request, post_id)

    if request.method == 'POST':
        form = CommentForm(request.POST)

        if form.is_valid():
            comment = form.save(commit=False)
            comment.author = request.user
            comment.post = post
            comment.save()
        else:
            context = {
                'post': post,
                'form': form,
                'comments': post.comments.select_related('author'),
            }
            return render(request, 'blog/detail.html', context)

    return redirect('blog:post_detail', post_id=post_id)


@login_required
def edit_comment(request, post_id, comment_id):
    comment = get_object_or_404(
        Comment,
        pk=comment_id,
        post_id=post_id,
    )

    if request.user != comment.author:
        return redirect(
            'blog:post_detail',
            post_id=post_id,
        )

    form = CommentForm(
        request.POST if request.method == 'POST' else None,
        instance=comment,
    )

    if form.is_valid():
        form.save()
        return redirect(
            'blog:post_detail',
            post_id=post_id,
        )

    context = {
        'form': form,
        'comment': comment,
    }
    return render(request, 'blog/comment.html', context)


@login_required
def delete_post(request, post_id):
    post = get_object_or_404(Post, pk=post_id)

    if request.user != post.author:
        return redirect(
            'blog:post_detail',
            post_id=post_id,
        )

    if request.method == 'POST':
        post.delete()
        return redirect(
            'blog:profile',
            username=request.user.username,
        )

    form = PostForm(instance=post)
    return render(request, 'blog/create.html', {'form': form})


@login_required
def delete_comment(request, post_id, comment_id):
    comment = get_object_or_404(
        Comment,
        pk=comment_id,
        post_id=post_id,
    )

    if request.user != comment.author:
        return redirect(
            'blog:post_detail',
            post_id=post_id,
        )

    if request.method == 'POST':
        comment.delete()
        return redirect(
            'blog:post_detail',
            post_id=post_id,
        )

    context = {
        'comment': comment,
    }
    return render(request, 'blog/comment.html', context)
