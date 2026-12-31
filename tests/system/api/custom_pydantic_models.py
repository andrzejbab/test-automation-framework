from pydantic import BaseModel


class ApiUserManagementActivate(BaseModel):
    error: str

class TokenRefreshUnauthorized(BaseModel):
    detail: str
    code: str

class AuthenticationMfaVerifyResponse(BaseModel):
    refresh: str
    access: str
    mfa_enabled: bool

class AuthenticationMfaDisableResponse(BaseModel):
    mfa_enabled: bool

class AuthenticationMfaDisableResponseInvalid(BaseModel):
    detail: str



# # 	
# Error: Unauthorized

# Response body
# Download
# {
#   "detail": "Given token not valid for any token type",
#   "code": "token_not_valid",
#   "messages": [
#     {
#       "token_class": "AccessToken",
#       "token_type": "access",
#       "message": "Token is expired"
#     }
#   ]
# }
    
