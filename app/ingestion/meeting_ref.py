"""Turn a Google Meet link or a bare id into a meeting id.

Accepts https://meet.google.com/<id> (query, fragment and later path
segments are ignored) or a bare id. Everything else is rejected with one of
three ValueError subclasses: WrongScheme, WrongHostName, InvalidPath.

Control characters are rejected before parsing because urlparse silently
deletes tab, CR and LF. A malformed URL such as "http://[" raises InvalidPath.
"""
import re
from urllib.parse import urlparse


# Error classes
class WrongHostName(ValueError):
    """
    Run when the Code catches a wrong Host of the url
    """
class WrongScheme(ValueError):
    """
    Run when the Code catches a wrong Scheme of the url
    """
class InvalidPath(ValueError):
    """
    Run when the Code catches an invalid path of the url
    """

# Patterns
_WHATWG_C0_CONTROL_OR_DELETE: str = r"[\x00-\x1f\x7f]"
_REQUIRED_HOST: str = "meet.google.com"
_ID_PATTERN: str = r"([a-z]{3}-[a-z]{4}-[a-z]{3})"

def meeting_id_parser(meeting_ref: str) -> str:
    """
    A function that takes meeting url and parse it to get a meeting id
    
    Args:  
        meeting_ref: the Url of the meeting to be parsed.
    
    Output: 
        meeting_id: the meeting id for being passed to the calendar api. 
    """
    # Processed URL 
    url = meeting_ref.lower().strip()
    if re.search(_WHATWG_C0_CONTROL_OR_DELETE, url): 
        raise InvalidPath(f"Control characters in input: {url!r}")
    
    try: 
        parsed_url = urlparse(url)
    except ValueError as err:
        raise InvalidPath(f"Malformed URL: {url!r}") from err
        
    # https:// -> Scheme
    # meet.google.com -> Netloc (Host)
    # /uzv-fppi-tbc/transcribe (Path)
    
    # Guard Check it compares
    if not parsed_url.scheme:
        bare_id = re.fullmatch(_ID_PATTERN, url)
        if bare_id:
            return bare_id.group(1) 
        raise InvalidPath(f"The ID is invalid: {url!r}")
    elif parsed_url.scheme == "https":
            if parsed_url.netloc == _REQUIRED_HOST:
                path = [segment for segment in parsed_url.path.split("/") if segment]
                if path: 
                    extracted_id = re.fullmatch(_ID_PATTERN, path[0])
                    if extracted_id:
                        return extracted_id.group(1)
                    raise InvalidPath(f"Invalid path: {url!r}")
                raise InvalidPath(f"No path segment in URL: {url!r}")
            raise WrongHostName(f"Wrong Host name: {parsed_url.netloc}") 
    raise WrongScheme(f"Wrong Scheme: {parsed_url.scheme}")