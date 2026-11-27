import utime
import gc


class Customer:
    def __init__(self, data):
        self.id = str(data['id'])
        self.name = data.get('customer_name') or 'Unnamed'
        self.category = data.get('category') or ''
        self.category_description = data.get('category_description') or ''
        self.geography = data.get('geography_name') or ''
        self.type = data.get('type')


class Contact:
    def __init__(self, data):
        self.id = str(data['id'])
        self.name = data.get('name') or 'Unnamed'
        self.title = data.get('title') or 'No title'
        self.company = data.get('company')
        self.phone = data.get('phone')
        self.contact_type = data.get('contact_type')


class Activity:
    def __init__(self, data):
        self.id = data.get('id')
        self.name = data.get('name') or 'Unnamed'
        self.activity_type = data.get('activity_type') or 'Activity'
        self.description = data.get('description')
        self.date = data.get('activity_date')
        self.owner = data.get('owner')
        self.location = data.get('location')


class CRMModel:
    def __init__(self, net):
        self.net = net
        self.base_url = 'https://iacademy.oracle.com/ords/ism6205/customer/'
        self.customers = []
        self.contacts = []
        self.activities = []
        self.selected_customer = None

    def retrievePages(self, endpoint, record_class):
        records = []
        offset = 0
        started = utime.ticks_ms()
        while True:
            url = self.base_url + endpoint
            if offset:
                url += '?offset=' + str(offset)
            print('CRMModel -> Net.getJson:', endpoint, 'offset', offset)
            start = utime.ticks_ms()
            data = self.net.getJson(url)
            elapsed = utime.ticks_diff(utime.ticks_ms(), start)
            if not isinstance(data, dict) or self.net.status_code != 200 or not isinstance(data.get('items'), list):
                raise RuntimeError('API failed: ' + endpoint)
            items = data['items']
            print('Net -> CRMModel:', len(items), 'records;', elapsed, 'ms')
            for item in items:
                records.append(record_class(item))
            more = data.get('hasMore', False)
            if more:
                next_offset = int(data.get('offset', offset)) + int(data.get('limit', len(items)))
                if not items or next_offset <= offset or int(data.get('offset', offset)) != offset:
                    raise RuntimeError('Pagination did not advance')
                offset = next_offset
            del items, data
            gc.collect()
            if not more:
                break
        print(endpoint, 'total:', len(records), 'records;', utime.ticks_diff(utime.ticks_ms(), started), 'ms; free memory:', gc.mem_free())
        return records

    def loadCustomers(self):
        self.customers = self.retrievePages('get_customers', Customer)
        return self.customers

    def selectCustomer(self, customer):
        start = utime.ticks_ms()
        contacts = self.retrievePages('get_contacts/' + customer.id, Contact)
        activities = self.retrievePages('get_activities/' + customer.id, Activity)
        self.selected_customer = customer
        self.contacts = contacts
        self.activities = activities
        print('Selected:', customer.name, '| Contacts:', len(contacts), '| Activities:', len(activities), '| Total selection ms:', utime.ticks_diff(utime.ticks_ms(), start))

    def clearSelection(self):
        self.selected_customer = None
        self.contacts = []
        self.activities = []
        gc.collect()

    def searchCustomers(self, query):
        query = query.strip().lower()
        if not query:
            return []
        results = []
        for customer in self.customers:
            name = customer.name.lower()
            if any(' '.join(name.split()[i:]).startswith(query) for i in range(len(name.split()))):
                results.append(customer)
        results.sort(key=lambda customer: customer.name.strip().lower())
        print('Search:', query, '| Results:', len(results))
        return results
