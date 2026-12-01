from rest_framework.renderers import JSONRenderer


class EnvelopeJSONRenderer(JSONRenderer):
    """
    Har successful response ko ek jaisa shape deta hai:
        {"success": true, "message": "...", "data": ...}
    Errors ka shape exceptions.py se aata hai:
        {"success": false, "message": "...", "errors": ...}
    """

    def render(self, data, accepted_media_type=None, renderer_context=None):
        response = (renderer_context or {}).get('response')
        status_code = response.status_code if response is not None else 200
        request = (renderer_context or {}).get('request')
        method = request.method if request is not None else 'GET'

        if status_code == 204 or data is None:
            return b''

        # Pehle se envelope mein ho (pagination ya custom message) to waise hi bhejo
        if isinstance(data, dict) and 'success' in data:
            return super().render(data, accepted_media_type, renderer_context)

        if status_code == 201:
            message = 'Created successfully.'
        elif method in ('PUT', 'PATCH'):
            message = 'Updated successfully.'
        elif method == 'POST':
            message = 'Action completed successfully.'
        else:
            message = 'Data fetched successfully.'

        envelope = {'success': status_code < 400, 'message': message, 'data': data}
        return super().render(envelope, accepted_media_type, renderer_context)
