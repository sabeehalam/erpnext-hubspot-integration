import requests
import os
from dotenv import load_dotenv

# ─── Load environment variables ────────────────────────
load_dotenv(dotenv_path='./config/.env')

ERPNEXT_URL    = os.getenv('ERPNEXT_URL')
ERPNEXT_KEY    = os.getenv('ERPNEXT_API_KEY')
ERPNEXT_SECRET = os.getenv('ERPNEXT_API_SECRET')
HUBSPOT_KEY    = os.getenv('HUBSPOT_API_KEY')

# ─── Headers ───────────────────────────────────────────
ERPNEXT_HEADERS = {
    'Authorization': f'token {ERPNEXT_KEY}:{ERPNEXT_SECRET}'
}

HUBSPOT_HEADERS = {
    'Authorization': f'Bearer {HUBSPOT_KEY}',
    'Content-Type': 'application/json'
}

# ─── STEP 1: Fetch customer from ERPNext ───────────────
def get_customer_from_erpnext(customer_name):
    print(f'\n[1] Fetching customer "{customer_name}" from ERPNext...')
    response = requests.get(
        f'{ERPNEXT_URL}/api/resource/Customer/{requests.utils.quote(customer_name)}',
        headers=ERPNEXT_HEADERS
    )
    response.raise_for_status()
    customer = response.json()['data']
    print(f'    ✓ Customer found: {customer["customer_name"]}')
    return customer

# ─── STEP 2: Check if contact already exists ───────────
def contact_exists_in_hubspot(email):
    print(f'\n[2] Checking if contact already exists in HubSpot...')
    try:
        body = {
            'filterGroups': [{
                'filters': [{
                    'propertyName': 'email',
                    'operator': 'EQ',
                    'value': email
                }]
            }]
        }
        response = requests.post(
            'https://api.hubapi.com/crm/v3/objects/contacts/search',
            json=body,
            headers=HUBSPOT_HEADERS
        )
        response.raise_for_status()
        if response.json().get('total', 0) > 0:
            print('    ⚠ Contact already exists — skipping')
            return True
        print('    ✓ No existing contact — safe to create')
        return False
    except Exception:
        return False

# ─── STEP 3: Create contact in HubSpot ─────────────────
def create_contact_in_hubspot(customer):
    print(f'\n[3] Creating contact in HubSpot...')
    name_parts = customer['customer_name'].strip().split(' ')
    body = {
        'properties': {
            'firstname': name_parts[0],
            'lastname':  ' '.join(name_parts[1:]) if len(name_parts) > 1 else '',
            'email':     customer.get('email_id', ''),
            'phone':     customer.get('mobile_no', ''),
            'company':   customer['customer_name']
        }
    }
    response = requests.post(
        'https://api.hubapi.com/crm/v3/objects/contacts',
        json=body,
        headers=HUBSPOT_HEADERS
    )
    response.raise_for_status()
    contact = response.json()
    print(f'    ✓ Contact created! HubSpot ID: {contact["id"]}')
    return contact

# ─── MAIN: Run the sync ────────────────────────────────
def sync_customer(customer_name):
    print('====================================')
    print(' ERPNext → HubSpot  |  Customer Sync')
    print('====================================')
    try:
        customer = get_customer_from_erpnext(customer_name)

        if customer.get('email_id'):
            if contact_exists_in_hubspot(customer['email_id']):
                return

        contact = create_contact_in_hubspot(customer)

        print('\n✅ Sync complete!')
        print(f'   ERPNext Customer : {customer["customer_name"]}')
        print(f'   HubSpot ID       : {contact["id"]}')

    except requests.exceptions.HTTPError as e:
        print(f'\n❌ API error: {e.response.status_code} — {e.response.text}')
    except Exception as e:
        print(f'\n❌ Sync failed: {str(e)}')

# ─── RUN ───────────────────────────────────────────────
if __name__ == '__main__':
    sync_customer('Test Customer')