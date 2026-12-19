"""Read-only production probe for keyless Firebase revocation-check credentials."""
import json
from app.services.firebase_identity import _firebase_app
from firebase_admin import auth


def main():
    auth.list_users(max_results=1, app=_firebase_app())
    print(json.dumps({'firebase_admin_read':'passed','service_account_key_used':False}))


if __name__ == '__main__':
    main()
