def role_of(user):
    if not user.is_authenticated:
        return ""
    if hasattr(user, "profile"):
        return user.profile.role
    return "owner" if user.is_superuser else ""