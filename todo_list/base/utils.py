from base.models import FriendRequest


def get_friend_request_or_false(sender, receiver):
    """Get an active friend request between two users, or return False."""
    try:
        return FriendRequest.objects.get(sender=sender, receiver=receiver, is_active=True)
    except FriendRequest.DoesNotExist:
        return False
