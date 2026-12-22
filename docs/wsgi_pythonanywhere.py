"""
Sample WSGI configuration for deploying PORTFOLIOX on PythonAnywhere.
Copy the contents below into your PythonAnywhere WSGI configuration file
and replace <yourusername> with your PythonAnywhere username.
"""

import os
import sys

project_home = '/home/<yourusername>/portfolio_builder'
if project_home not in sys.path:
    sys.path.insert(0, project_home)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'portfolio_site.settings')

from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
