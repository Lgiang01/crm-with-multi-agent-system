import hmac
import requests
from hashlib import sha1
from base64 import b64decode
from django.conf import settings
from django.http import HttpResponse
from django.http import HttpRequest
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.utils.translation import gettext as _
from typing import Optional
from typing import Tuple

from common.utils.helpers import add_phone_q_params
from crm.models import Contact
from crm.models import Deal
from crm.models import Lead


def extract_voip_data_string(post_dict) -> str:
    """Extract HMAC data string based on VoIP event."""
    event = post_dict.get('event')
    if event == 'NOTIFY_OUT_END':
        phone = post_dict.get('destination', '')
        internal = post_dict.get('internal', '')
        call_start = post_dict.get('call_start', '')
        return internal + phone + call_start
    elif event == 'NOTIFY_END':
        phone = post_dict.get('caller_id', '')
        called_did = post_dict.get('called_did', '')
        call_start = post_dict.get('call_start', '')
        return phone + called_did + call_start
    return ''


@method_decorator(csrf_exempt, name='dispatch')
class VoIPWebHook(View):
    """WebHook for Zadarma VoIP provider"""

    @staticmethod
    def get(request):
        return HttpResponse(request.GET.get('zd_echo'), '')

    @staticmethod
    def post(request):
        event = request.POST.get('event')
        if event == 'NOTIFY_RECORD':
            return HttpResponse('')

        data = extract_voip_data_string(request.POST)

        if getattr(settings, 'MIGRATION_FENCE_ENABLED', False):
            if not is_authenticated(request, data):
                from common.utils.fence import audit_fence_rejection
                audit_fence_rejection('voip_unauthenticated_blocked', request=request, details={'event': event})
                return HttpResponse('Forbidden', status=403)
            from common.utils.fence import spool_ingress_payload, audit_fence_rejection
            spool_ingress_payload(
                'voip',
                request.POST.dict(),
                headers=dict(request.headers),
                client_ip=request.META.get('REMOTE_ADDR'),
                signature=request.headers.get('Signature')
            )
            audit_fence_rejection('voip_webhook_spooled', request=request, details={'event': event})
            return HttpResponse('OK', status=200)

        phone: str = ''
        entry: str = ''
        e: str = ''
        init_str = full_name = deal = ''
        # call status
        answered = request.POST.get('disposition') == 'answered'
        if event == 'NOTIFY_OUT_END':
            init_str = _('An outgoing call to')
            phone = request.POST.get('destination', '')
        elif event == 'NOTIFY_END':
            init_str = _('An incoming call from')
            phone = request.POST.get('caller_id', '')

        if is_authenticated(request, data):
            duration = round(int(request.POST.get('duration'))/60, 1)
            # if phone:
            contact, lead, deal, e = find_objects_by_phone(phone)
            if not e:
                obj = contact or lead
                if obj:
                    obj.was_in_touch_today()
                    full_name = obj.full_name
        
                if deal:
                    duration_str = _(f'(duration: {duration} minutes)')
                    entry = f'{init_str} {full_name} {duration_str}.'
                    deal.add_to_workflow(entry)
                    deal.save()
                    
                if not any((contact, lead, deal)) and settings.VOIP_FORWARD_DATA:
                    url = settings.VOIP_FORWARD_URL
                    headers = {'Signature': request.headers['Signature']}
                    requests.post(url, data=request.POST, headers=headers)

        return HttpResponse('')
    

def is_authenticated(request: HttpRequest, data: str) -> bool:
    """Authenticate request"""
    if not data:
        return False
    signature = request.headers.get('Signature')
    backend = next(
        b for b in settings.VOIP 
        if b['PROVIDER'] == 'Zadarma'
    )
    ip = request.META['REMOTE_ADDR']
    if ip != backend['IP']:
        if ip != settings.VOIP_FORWARDING_IP:
            return False
    secret = backend['OPTIONS']['secret']
    hmac_h = hmac.new(
        secret.encode(), 
        data.encode(), 
        sha1
    )     
    bts = bytes(hmac_h.hexdigest(), 'utf8')
    return True if b64decode(signature) == bts else False


def find_objects_by_phone(phone: str) -> \
        Tuple[Optional[Contact], Optional[Lead], Optional[Deal], str]:
    """Search Contact, Lead and active Deal by phone number"""
    params = contact = lead = deal = None
    q_params = add_phone_q_params(phone)
    try:
        contact = Contact.objects.filter(q_params).first()
    except Exception as e:
        return contact, lead, deal, str(e)
    if contact:
        params = {'contact_id': contact.id, 'active': True}
    else:
        lead = Lead.objects.filter(q_params).first()
        if lead:
            params = {'lead_id': lead.id, 'active': True}
    if any((contact, lead)):
        deal = Deal.objects.filter(**params).order_by('-update_date').first()

    return contact, lead, deal, ''
