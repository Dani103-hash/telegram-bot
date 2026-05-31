def is_admin(user_id: int, admin_list: list[int]) -> bool:
    return user_id in admin_list


def truncate(text: str, max_len: int) -> str:
    if len(text) <= max_len:
        return text
    return text[: max_len - 3] + "..."
