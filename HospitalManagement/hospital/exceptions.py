import logging

from django.conf import settings
from django.db.models import ProtectedError
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)

DEFAULT_MESSAGES = {
    400: 'Validation failed. Please check the data you sent.',
    401: 'Authentication credentials were not provided or are invalid.',
    403: 'You do not have permission to perform this action.',
    404: 'Requested record was not found.',
    405: 'This HTTP method is not allowed here.',
}


def api_exception_handler(exc, context):
    """Har error ko {"success": false, "message": ..., "errors": ...} shape mein bhejta hai."""
    if isinstance(exc, ProtectedError):
        return Response({
            'success': False,
            'message': 'This record cannot be deleted because other records depend on it.',
            'errors': {'detail': 'Delete the linked records first, or deactivate this record instead.'},
        }, status=status.HTTP_400_BAD_REQUEST)

    response = exception_handler(exc, context)

    if response is None:  # koi unexpected error -> 500
        logger.exception('Unhandled error in API', exc_info=exc)
        body = {'success': False, 'message': 'Internal server error.'}
        if settings.DEBUG:
            body['errors'] = {'detail': f'{type(exc).__name__}: {exc}'}
        return Response(body, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    code = response.status_code
    errors = response.data
    message = DEFAULT_MESSAGES.get(code, 'Request failed.')
    if isinstance(errors, dict) and set(errors.keys()) == {'detail'}:
        message = str(errors['detail'])
    response.data = {'success': False, 'message': message, 'errors': errors}
    return response
