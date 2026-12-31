"""Run before publishing. Exits with an error if any stand-in or broken content is left."""
import sys

from app.configs.app_config import settings
from app.utils.content import ContentError, publish_problems

try:
    problems = publish_problems(settings.flask_config['CONTENT_DIR'])
except ContentError as error:
    problems = [str(error)]

for problem in problems:
    print('-', problem)
print('Not ready to publish.' if problems else 'Content is ready to publish.')
sys.exit(bool(problems))
