"""Configuration settings for the bidsinfoglobal system."""

# Temporary and log directory paths
TMP_DIR = 'D:/jsonfile'
LOG_PATH = 'D:/logs'

# Path to assets directory
ASSETS_PATH = "D:/bigscrapping/live_scripts/assets"

# Date and time format settings
DATE_FORMAT = '%Y/%m/%d'
TIME_FORMAT = '%H:%M:%S'
DATETIME_FORMAT = DATE_FORMAT + ' ' + TIME_FORMAT

# Fieldnames
CA_FIELDS = [
            'org_name', 'org_address', 'telephone_no', 'fax_number', 'title', 'email', 'contact_person',
            'big_ref_no', 'documents', 'bidding_type', 'project_location', 'contractor_details',
            'tender_notice_no', 'description', 'sectors', 'regions', 'cpv_codes', 'funding_agency',
            'original_awards_publish_date', 'awards_published_date', 'script_name', 'uid'
]

PI_FIELDS = [
            'project_id', 'project_name', 'project_background', 'project_location', 'project_status',
            'original_project_publishing_date', 'estimated_project_completion_date', 'client_name', 'client_address',
            'sectors', 'regions', 'cpv_codes', 'funding_agency', 'project_publishing_date', 'script_name', 'uid'
]

TD_FIELDS = [
            'authority_name', 'address', 'telephone', 'fax_number', 'email', 'contact_person',
            'big_ref_no', 'description', 'tender_type', 'tender_no', 'tender_competition',
            'original_published_date', 'closing_date', 'country', 'emd', 'estimated_cost', 'documents',
            'sectors', 'regions', 'cpv_codes', 'funding_agency', 'tender_title', 'published_date', 'script_name', 'uid'
]

GR_FIELDS = [
            'donor', 'contact_information', 'location', 'big_ref_no', 'title', 'grants_type', 'status',
            'value', 'type_of_services', 'sectors', 'regions', 'cpv_codes', 'funding_agency',
            'deadline', 'duration', 'attachment', 'original_post_date', 'post_date', 'script_name', 'uid'
]
