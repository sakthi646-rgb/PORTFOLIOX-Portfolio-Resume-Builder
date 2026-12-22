from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from django.utils.html import format_html

from .models import (
    Achievement,
    Analytics,
    Certification,
    ContactMessage,
    Education,
    Experience,
    Portfolio,
    PortfolioSection,
    PortfolioTemplate,
    Project,
    Resume,
    Skill,
    TemplateFavorite,
)


class CustomUserAdmin(BaseUserAdmin):
    list_display = ('username', 'email', 'first_name', 'last_name', 'is_staff', 'is_active', 'date_joined')
    list_filter = ('is_staff', 'is_superuser', 'is_active', 'date_joined')
    search_fields = ('username', 'email', 'first_name', 'last_name')
    readonly_fields = ('date_joined', 'last_login')
    list_per_page = 25


admin.site.unregister(User)
admin.site.register(User, CustomUserAdmin)


@admin.register(PortfolioTemplate)
class PortfolioTemplateAdmin(admin.ModelAdmin):
    list_display = ('name', 'identifier', 'is_active', 'preview_thumb', 'created_at')
    list_filter = ('is_active',)
    search_fields = ('name', 'identifier', 'description')
    readonly_fields = ('created_at',)
    list_per_page = 20

    @admin.display(description='Preview')
    def preview_thumb(self, obj):
        if obj.preview_image:
            return format_html('<img src="{}" style="height:36px;border-radius:4px;" />', obj.preview_image.url)
        return '-'


class SkillInline(admin.TabularInline):
    model = Skill
    extra = 0


class PortfolioSectionInline(admin.TabularInline):
    model = PortfolioSection
    extra = 0


@admin.register(Portfolio)
class PortfolioAdmin(admin.ModelAdmin):
    list_display = (
        'portfolio_title',
        'full_name',
        'user',
        'slug',
        'selected_template',
        'is_published',
        'profile_thumb',
        'updated_at',
    )
    list_filter = ('is_published', 'selected_template', 'created_at', 'updated_at')
    search_fields = ('portfolio_title', 'full_name', 'slug', 'user__username', 'email')
    readonly_fields = ('created_at', 'updated_at', 'profile_thumb')
    inlines = [SkillInline, PortfolioSectionInline]
    list_per_page = 25

    @admin.display(description='Photo')
    def profile_thumb(self, obj):
        if obj.profile_picture:
            return format_html(
                '<img src="{}" style="height:36px;width:36px;object-fit:cover;border-radius:50%;" />',
                obj.profile_picture.url,
            )
        return '-'


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ('name', 'portfolio', 'category', 'proficiency', 'display_order')
    list_filter = ('category',)
    search_fields = ('name', 'portfolio__portfolio_title', 'portfolio__full_name')
    list_per_page = 30


@admin.register(Education)
class EducationAdmin(admin.ModelAdmin):
    list_display = ('degree', 'department', 'institution_name', 'portfolio', 'start_year', 'end_year', 'grade_or_cgpa')
    list_filter = ('start_year', 'end_year')
    search_fields = ('institution_name', 'degree', 'department', 'portfolio__full_name')
    list_per_page = 25


@admin.register(Experience)
class ExperienceAdmin(admin.ModelAdmin):
    list_display = ('job_title', 'company_name', 'employment_type', 'portfolio', 'start_date', 'end_date', 'currently_working')
    list_filter = ('employment_type', 'currently_working')
    search_fields = ('company_name', 'job_title', 'portfolio__full_name')
    list_per_page = 25


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ('title', 'portfolio', 'is_featured', 'display_order', 'project_thumb')
    list_filter = ('is_featured',)
    search_fields = ('title', 'technologies_used', 'portfolio__full_name')
    list_per_page = 25

    @admin.display(description='Thumbnail')
    def project_thumb(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="height:36px;border-radius:4px;" />', obj.image.url)
        return '-'


@admin.register(Certification)
class CertificationAdmin(admin.ModelAdmin):
    list_display = ('certificate_name', 'issuing_organization', 'portfolio', 'issue_date')
    list_filter = ('issue_date',)
    search_fields = ('certificate_name', 'issuing_organization', 'portfolio__full_name')
    list_per_page = 25


@admin.register(Achievement)
class AchievementAdmin(admin.ModelAdmin):
    list_display = ('title', 'portfolio', 'achievement_date')
    list_filter = ('achievement_date',)
    search_fields = ('title', 'description', 'portfolio__full_name')
    list_per_page = 25


@admin.register(Resume)
class ResumeAdmin(admin.ModelAdmin):
    list_display = ('title', 'portfolio', 'selected_template', 'created_at', 'updated_at')
    list_filter = ('selected_template', 'created_at')
    search_fields = ('title', 'portfolio__portfolio_title', 'portfolio__full_name')
    readonly_fields = ('created_at', 'updated_at')
    list_per_page = 25


@admin.register(Analytics)
class AnalyticsAdmin(admin.ModelAdmin):
    list_display = ('portfolio', 'event_type', 'device_category', 'visitor_id', 'timestamp')
    list_filter = ('event_type', 'device_category', 'timestamp')
    search_fields = ('portfolio__slug', 'portfolio__full_name', 'visitor_id')
    readonly_fields = ('portfolio', 'event_type', 'timestamp', 'visitor_id', 'device_category')
    list_per_page = 50


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ('subject', 'sender_name', 'email', 'portfolio', 'is_read', 'created_at')
    list_filter = ('is_read', 'created_at')
    search_fields = ('sender_name', 'email', 'subject', 'message', 'portfolio__full_name')
    readonly_fields = ('created_at',)
    list_per_page = 25


@admin.register(PortfolioSection)
class PortfolioSectionAdmin(admin.ModelAdmin):
    list_display = ('portfolio', 'section_name', 'display_order', 'is_visible')
    list_filter = ('section_name', 'is_visible')
    search_fields = ('portfolio__slug', 'portfolio__portfolio_title')
    list_per_page = 40


@admin.register(TemplateFavorite)
class TemplateFavoriteAdmin(admin.ModelAdmin):
    list_display = ('user', 'template', 'created_at')
    list_filter = ('template', 'created_at')
    search_fields = ('user__username', 'template__name', 'template__identifier')
    list_per_page = 30
