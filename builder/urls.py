from django.urls import path

from . import api_views, auth_views, public_views, views

app_name = 'builder'

urlpatterns = [
    # Public & Landing
    path('', public_views.LandingPageView.as_view(), name='landing'),
    path('templates/', public_views.template_gallery_view, name='template_gallery'),
    path('templates/<slug:identifier>/preview/', public_views.template_sample_preview_view, name='template_preview'),
    path('templates/<slug:identifier>/sample-resume/', public_views.template_sample_resume_view, name='template_sample_resume'),
    path('templates/<slug:identifier>/use/', public_views.use_template_view, name='use_template'),
    path('p/<slug:slug>/', public_views.public_portfolio_view, name='public_portfolio'),
    path('p/<slug:slug>/resume/', public_views.public_portfolio_resume_download, name='public_portfolio_resume'),

    # Authentication & Settings
    path('register/', auth_views.RegisterView.as_view(), name='register'),
    path('login/', auth_views.CustomLoginView.as_view(), name='login'),
    path('logout/', auth_views.CustomLogoutView.as_view(), name='logout'),
    path('password-reset/', auth_views.CustomPasswordResetView.as_view(), name='password_reset'),
    path('password-reset/done/', auth_views.CustomPasswordResetDoneView.as_view(), name='password_reset_done'),
    path('reset/<uidb64>/<token>/', auth_views.CustomPasswordResetConfirmView.as_view(), name='password_reset_confirm'),
    path('reset/done/', auth_views.CustomPasswordResetCompleteView.as_view(), name='password_reset_complete'),
    path('settings/', auth_views.account_settings_view, name='account_settings'),

    # Dashboard & Portfolio Management
    path('dashboard/', views.DashboardView.as_view(), name='dashboard'),
    path('portfolios/', views.PortfolioListView.as_view(), name='portfolio_list'),
    path('portfolios/create/', views.portfolio_create_view, name='portfolio_create'),
    path('portfolios/<int:pk>/wizard/<int:step>/', views.portfolio_wizard_view, name='portfolio_wizard'),
    path('portfolios/<int:pk>/edit/', views.portfolio_editor_view, name='portfolio_editor'),
    path('portfolios/<int:pk>/preview/', views.portfolio_preview_view, name='portfolio_preview'),
    path('portfolios/<int:pk>/toggle-publish/', views.portfolio_toggle_publish_view, name='portfolio_toggle_publish'),
    path('portfolios/<int:pk>/duplicate/', views.portfolio_duplicate_view, name='portfolio_duplicate'),
    path('portfolios/<int:pk>/delete/', views.PortfolioDeleteView.as_view(), name='portfolio_delete'),

    # Section Managers
    path('personal-info/', views.personal_info_manage_view, name='personal_info_manage'),
    path('skills/', views.skill_manage_view, name='skill_manage'),
    path('education/', views.education_manage_view, name='education_manage'),
    path('experience/', views.experience_manage_view, name='experience_manage'),
    path('projects/', views.project_manage_view, name='project_manage'),
    path('certifications/', views.certification_manage_view, name='certification_manage'),
    path('achievements/', views.achievement_manage_view, name='achievement_manage'),

    # Resume Builder
    path('resumes/', views.resume_list_view, name='resume_list'),
    path('resumes/create/', views.resume_create_view, name='resume_create'),
    path('resumes/<int:pk>/edit/', views.resume_edit_view, name='resume_edit'),
    path('resumes/<int:pk>/preview/', views.resume_preview_view, name='resume_preview'),
    path('resumes/<int:pk>/download/', views.resume_download_view, name='resume_download'),
    path('resumes/<int:pk>/delete/', views.ResumeDeleteView.as_view(), name='resume_delete'),

    # Analytics & Messages
    path('analytics/', views.analytics_dashboard_view, name='analytics_dashboard'),
    path('messages/', views.message_list_view, name='message_list'),

    # JSON Endpoints for Live Editor
    path('api/portfolios/<int:pk>/autosave/', api_views.autosave_portfolio_api, name='api_portfolio_autosave'),
    path('api/portfolios/<int:pk>/sections/reorder/', api_views.reorder_sections_api, name='api_sections_reorder'),
    path('api/portfolios/<int:pk>/reset-customization/', api_views.reset_customization_api, name='api_reset_customization'),
    path('api/portfolios/<int:pk>/skills/reorder/', api_views.reorder_skills_api, name='api_skills_reorder'),
    path('api/templates/<slug:identifier>/favorite/', api_views.toggle_favorite_template_api, name='api_template_favorite'),
]
