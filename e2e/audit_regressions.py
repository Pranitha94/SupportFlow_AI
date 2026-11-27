"""Real-browser regression for ticket workspace isolation (no mocked API)."""
import json, os, uuid
import httpx
from playwright.sync_api import sync_playwright, expect

BASE = os.environ.get('APP_URL', 'http://127.0.0.1:5173')


def run():
    with httpx.Client(base_url=BASE, timeout=20) as api:
        response = api.post('/api/auth/login', json={'email': 'customer@example.test', 'password': 'LocalDemo!123'})
        response.raise_for_status()
        headers = {'Authorization': 'Bearer '+response.json()['access_token']}
        suffix = uuid.uuid4().hex[:8]
        tickets = []
        for label, category, priority in [('A', 'billing', 'low'), ('B', 'technical', 'urgent')]:
            response = api.post('/api/tickets', headers=headers, json={'title': 'Audit workspace '+label+' '+suffix, 'description': 'Synthetic '+category+' support request for browser workspace isolation.', 'category': category, 'priority': priority})
            response.raise_for_status()
            tickets.append(response.json())
    with sync_playwright() as p:
        browser = p.chromium.launch(channel='chromium')
        page = browser.new_page()
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto(BASE)
        page.get_by_label('Email address').fill('agent@example.test')
        page.get_by_label('Password', exact=True).fill('LocalDemo!123')
        page.get_by_role('button', name='Sign in', exact=True).click()
        expect(page.get_by_role('heading', name='Support inbox')).to_be_visible()
        page.goto(BASE+'/tickets/'+str(tickets[0]['id']))
        expect(page.get_by_role('heading', name=tickets[0]['title'], exact=True)).to_be_visible()
        page.get_by_label('Reply message').fill('Unsaved text belongs only to ticket A.')
        page.get_by_label('Internal note', exact=True).check()
        page.get_by_role('button', name='Classify ticket', exact=True).click()
        expect(page.get_by_text('Suggested category', exact=True)).to_be_visible()
        # Exercise BrowserRouter's history boundary without a full-page reload.
        page.evaluate("id => { history.pushState({}, '', '/tickets/'+id); dispatchEvent(new PopStateEvent('popstate')); }", tickets[1]['id'])
        expect(page.get_by_role('heading', name=tickets[1]['title'], exact=True)).to_be_visible()
        expect(page.get_by_label('Reply message')).to_have_value('')
        expect(page.get_by_label('Internal note', exact=True)).not_to_be_checked()
        expect(page.get_by_label('Ticket category')).to_have_value('technical')
        expect(page.get_by_label('Ticket priority')).to_have_value('urgent')
        expect(page.get_by_text('Suggested category', exact=True)).not_to_be_visible()
        assert not errors, errors
        browser.close()
    print(json.dumps({'journeys': 1, 'passed': 1, 'coverage': 'same-route ticket identity, composer, internal flag, workflow and prediction isolation', 'mocked_api': False}))


if __name__ == '__main__':
    run()
