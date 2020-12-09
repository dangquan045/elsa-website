# -*- coding: utf-8 -*-
__author__ = "Tomia"
__maintainer__ = "Tomia"
__email__ = "tomia@elsanow.io"

import logging
import re
from re import IGNORECASE
from re import compile as re_compile
from smtplib import SMTP, SMTPNotSupportedError, SMTPServerDisconnected
from socket import error as socketerror
from socket import gethostname
from typing import Optional, Iterable, Tuple

from dns.exception import Timeout
from dns.rdtypes.ANY.MX import MX
from dns.resolver import (
    NXDOMAIN, YXDOMAIN, Answer, NoAnswer, NoNameservers)
from dns.version import version as dns_version
from idna.core import IDNAError, encode

if dns_version <= '1.16.0':
    from dns.resolver import query as resolve
else:
    from dns.resolver import resolve

logger = logging.getLogger(__name__)

WSP = r'[\s]'
CRLF = r'(?:\r\n)'
NO_WS_CTL = r'\x01-\x08\x0b\x0c\x0f-\x1f\x7f'
QUOTED_PAIR = r'(?:\\.)'
FWS = r'(?:(?:' + WSP + r'*' + CRLF + r')?' + WSP + r'+)'
CTEXT = r'[' + NO_WS_CTL + r'\x21-\x27\x2a-\x5b\x5d-\x7e]'
CCONTENT = r'(?:' + CTEXT + r'|' + QUOTED_PAIR + r')'

COMMENT = r'\((?:' + FWS + r'?' + CCONTENT + r')*' + FWS + r'?\)'
CFWS = r'(?:' + FWS + r'?' + COMMENT + ')*(?:' + FWS + '?' + COMMENT + '|' + FWS + ')'
ATEXT = r'[\w!#$%&\'\*\+\-/=\?\^`\{\|\}~]'
ATOM = CFWS + r'?' + ATEXT + r'+' + CFWS + r'?'
DOT_ATOM_TEXT = ATEXT + r'+(?:\.' + ATEXT + r'+)*'
DOT_ATOM = CFWS + r'?' + DOT_ATOM_TEXT + CFWS + r'?'
QTEXT = r'[' + NO_WS_CTL + r'\x21\x23-\x5b\x5d-\x7e]'
QCONTENT = r'(?:' + QTEXT + r'|' + QUOTED_PAIR + r')'
QUOTED_STRING = CFWS + r'?' + r'"(?:' + FWS + r'?' + QCONTENT + r')*' + FWS + r'?' + r'"' + CFWS + r'?'
LOCAL_PART = r'(?:' + DOT_ATOM + r'|' + QUOTED_STRING + r')'
DTEXT = r'[' + NO_WS_CTL + r'\x21-\x5a\x5e-\x7e]'
DCONTENT = r'(?:' + DTEXT + r'|' + QUOTED_PAIR + r')'
DOMAIN_LITERAL = CFWS + r'?' + r'\[' + r'(?:' + FWS + r'?' + DCONTENT + \
                 r')*' + FWS + r'?\]' + CFWS + r'?'
DOMAIN = r'(?:' + DOT_ATOM + r'|' + DOMAIN_LITERAL + r')'
ADDR_SPEC = LOCAL_PART + r'@' + DOMAIN

VALID_ADDRESS_REGEXP = '^' + ADDR_SPEC + '$'

##  regex check

HOST_REGEX = re_compile(
    # max length for domain name labels is 63 characters per RFC 1034
    r'((?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+)'
    r'(?:[A-Z0-9-]{2,63}(?<!-))\Z', IGNORECASE)
LITERAL_REGEX = re_compile(
    # literal form, ipv4 or ipv6 address (SMTP 4.1.3)
    r'\[([A-f0-9:\.]+)\]\Z', IGNORECASE)
USER_REGEX = re_compile(
    # dot-atom
    r"(^[-!#$%&'*+/=?^_`{}|~0-9A-Z]+(\.[-!#$%&'*+/=?^_`{}|~0-9A-Z]+)*\Z"
    # quoted-string
    r'|^"([\001-\010\013\014\016-\037!#-\[\]-\177]|\\[\001-\011\013'
    r'\014\016-\177])*"\Z)', IGNORECASE)


class EmailValidationError(BaseException):
    message = 'Unknow Error'

    def __str__(self):
        return self.message


class AddressFormatError(EmailValidationError):
    """Raised when the email address has an invalid format."""
    message = 'Invalid email address.'


class FromAddressFormatError(EmailValidationError):
    """
    Raised when the from email address used for the MX check has an
    invalid format.
    """
    message = 'Invalid "From:" email address.'


class DomainBlacklistedError(EmailValidationError):
    """
    Raised when the domain of the email address is blacklisted on
    https://github.com/martenson/disposable-email-domains.
    """
    message = 'Domain blacklisted.'


class DomainNotFoundError(EmailValidationError):
    """Raised when the domain is not found."""
    message = 'Domain not found.'


class NoNameserverError(EmailValidationError):
    """Raised when the domain does not resolve by nameservers in time."""
    message = 'No nameserver found for domain.'


class DNSTimeoutError(EmailValidationError):
    """Raised when the domain lookup times out."""
    message = 'Domain lookup timed out.'


class DNSConfigurationError(EmailValidationError):
    """
    Raised when the DNS entries for this domain are falsely configured.
    """
    message = 'Misconfigurated DNS entries for domain.'


class NoMXError(EmailValidationError):
    """Raised then the domain has no MX records configured."""
    message = 'No MX record for domain found.'


class NoValidMXError(EmailValidationError):
    message = 'No valid MX record for domain found.'


class AddressNotDeliverableError(EmailValidationError):
    """Raised when a non-ambigious resulted lookup fails."""
    message = 'Email address undeliverable:'

    def __init__(self, error_messages: Iterable):
        self.error_messages = error_messages

    def __str__(self) -> str:
        return '\n'.join([self.message] + self.error_messages)


class ProtocolError(Exception):
    """Raised when there is an error during the SMTP conversation."""


class EmailAddress:
    """
        Internally used class to hold an email address.
        This class featuers splitting the email address into user and domain
        part as well as converting internationalized domain name into the
        ASCII-compatible encoding (ACE) according to the IDNA standard.
        """

    def __init__(self, address: str):
        self._address = address

        # Split email address into user and domain part.
        try:
            self._user, self._domain = self._address.rsplit('@', 1)
        except ValueError:
            raise AddressFormatError

        # Convert internationalized domain name into the ACE encoding
        if self.domain_literal_ip:
            self._ace_domain = self._domain
        else:
            try:
                self._ace_domain = encode(self._domain).decode('ascii')
            except IDNAError:
                raise AddressFormatError

    @property
    def user(self) -> str:
        """
        The username part of the email address, that is the part before
        the "@" sign.
        """
        return self._user

    @property
    def domain(self) -> str:
        """
        The domain part of the email address, that is the part after the
        "@" sign.
        """
        return self._domain

    @property
    def domain_literal_ip(self) -> Optional[str]:
        """
        If the domain part of the email address is a literal IP address
        enclosed in brackets, that IP address (without the brackets) is
        returned. Otherwise, `None` is returned.
        """
        if self._domain.startswith('[') and self._domain.endswith(']'):
            return self._domain[1:-1]

    @property
    def ace(self) -> str:
        """The ASCII-compatible encoding for the email address."""
        return '@'.join((self._user, self._ace_domain))

    @property
    def ace_domain(self) -> str:
        """
        The ASCII-compatible encoding for the domain part of the email
        address.
        """
        return self._ace_domain


def regex_check(address) -> bool:
    # Validate user part.
    if not USER_REGEX.match(address.user):
        raise AddressFormatError

    # Validate domain part.
    if address.domain_literal_ip:
        literal_match = LITERAL_REGEX.match(address.ace_domain)
        if literal_match is None:
            raise AddressFormatError
    else:
        if HOST_REGEX.match(address.ace_domain) is None:
            raise AddressFormatError

    # All validations successful.
    return True


def _check_mx_records(mx_records: list,
                      smtp_timeout: int,
                      helo_host: str,
                      from_address: EmailAddress,
                      email_address: EmailAddress,
                      debug: bool) -> Optional[bool]:
    error_messages = []
    found_ambigious = False
    for mx_record in mx_records:
        try:
            found_ambigious |= _check_one_mx(
                error_messages=error_messages, mx_record=mx_record,
                helo_host=helo_host, from_address=from_address,
                email_address=email_address, smtp_timeout=smtp_timeout,
                debug=debug)
        except StopIteration:
            return True
    # If any of the mx servers behaved ambigious, return None, otherwise raise
    # an exception containing the collected error messages.
    if not found_ambigious:
        raise AddressNotDeliverableError(error_messages)


def _check_one_mx(error_messages: list,
                  mx_record: str,
                  helo_host: str,
                  from_address: EmailAddress,
                  email_address: EmailAddress,
                  smtp_timeout: int,
                  debug: bool) -> bool:
    """
    Check one MX server, return the `is_ambigious` boolean or raise
    `StopIteration` if this MX accepts the email.
    """
    try:
        result = _smtp_converse(mx_record=mx_record,
                                smtp_timeout=smtp_timeout,
                                debug=debug,
                                helo_host=helo_host,
                                from_address=from_address,
                                email_address=email_address)
    except SMTPServerDisconnected:
        return True
    except (socketerror, ProtocolError) as error:
        error_messages.append(f'{mx_record}: {error}')
        return False

    if result:
        error_messages.append(f'{mx_record}: {result[0]} {result[1]}')
        return True

    return False


def _smtp_converse(mx_record: str,
                   smtp_timeout: int,
                   debug: bool,
                   helo_host: str,
                   from_address: EmailAddress,
                   email_address: EmailAddress) -> Optional[Tuple[int, str]]:
    """
    Do the `SMTP` conversation, handle errors in the caller.
    Return a `tuple(code, message)` when ambigious, or raise
    `StopIteration` if the conversation points out an existing email.
    """
    smtp = SMTP(timeout=smtp_timeout, host=mx_record)
    smtp.set_debuglevel(debuglevel=2 if debug else False)
    _smtp_ehlo_tls(smtp=smtp, helo_host=helo_host)
    _smtp_mail(smtp=smtp, from_address=from_address)
    code, message = smtp.rcpt(recip=email_address.ace)
    smtp.quit()
    if code == 250:
        raise StopIteration
    elif 400 <= code <= 499:
        # Ambigious return code, can be graylist, temporary problems,
        # quota or mailsystem error
        return code, message.decode(errors='ignore')


def _get_mx_records(domain: str,
                    timeout: int) -> list:
    """
    Return a list of hostnames in the MX record, raise an exception on
    any issues.
    """
    try:
        records = resolve(
            qname=domain, rdtype=15, lifetime=timeout)  # type: Answer
    except NXDOMAIN:
        raise DomainNotFoundError
    except NoNameservers:
        raise NoNameserverError
    except Timeout:
        raise DNSTimeoutError
    except YXDOMAIN:
        raise DNSConfigurationError
    except NoAnswer:
        raise NoMXError
    to_check = dict()
    for record in records:  # type: MX
        dns_str = record.exchange.to_text()  # type: str
        to_check[dns_str] = dns_str[:-1] if dns_str.endswith('.') else dns_str
    result = [k for k, v in to_check.items() if HOST_REGEX.search(string=v)]
    if not result:
        raise NoValidMXError

    return result


def _smtp_mail(smtp: SMTP,
               from_address: EmailAddress):
    """Send and evaluate the `MAIL FROM` command."""
    code, message = smtp.mail(sender=from_address.ace)
    if code >= 300:
        # RCPT TO bails out, no further SMTP commands are acceptable
        message = message.decode(errors='ignore')
        raise ProtocolError(f'RCPT TO failed: {message}')


def _smtp_ehlo_tls(smtp: SMTP,
                   helo_host: str):
    """
    Try and start the TLS session, fall back to unencrypted when
    unavailable.
    """
    code, message = smtp.ehlo(name=helo_host)
    if code >= 300:
        # EHLO bails out, no further SMTP commands are acceptable
        message = message.decode(errors='ignore')
        raise ProtocolError(f'EHLO failed: {message}')
    try:
        smtp.starttls()
        code, message = smtp.ehlo(name=helo_host)
    except SMTPNotSupportedError as exc:
        logger.exception('XXX', exc)
        # The server does not support the STARTTLS extension
        pass
    except RuntimeError:
        # SSL/TLS support is not available to your Python interpreter
        pass


def mx_check(email_address: EmailAddress,
             debug: bool,
             from_address: Optional[EmailAddress] = None,
             helo_host: Optional[str] = None,
             smtp_timeout: int = 10,
             dns_timeout: int = 10,
             ) -> Optional[bool]:
    """
    Return `True` if the host responds with a deliverable response code,
    `False` if not-deliverable.
    Also, return `None` if there if couldn't provide a conclusive result
    (e.g. temporary errors or graylisting).
    """
    host = helo_host or gethostname()
    from_address = from_address or email_address
    if email_address.domain_literal_ip:
        mx_records = [email_address.domain_literal_ip]
    else:
        mx_records = _get_mx_records(domain=email_address.domain,
                                     timeout=dns_timeout)
    return _check_mx_records(mx_records=mx_records,
                             smtp_timeout=smtp_timeout,
                             helo_host=host,
                             from_address=from_address,
                             email_address=email_address,
                             debug=debug)


def validate_email_or_fail(email_address: str,
                           check_regex: bool = True,
                           check_mx: bool = True,
                           from_address: Optional[str] = None,
                           helo_host: Optional[str] = None,
                           smtp_timeout: int = 10, dns_timeout: int = 10,
                           debug: bool = False) -> Optional[bool]:
    """
    Return `True` if the email address validation is successful, `None` if the
    validation result is ambigious, and raise an exception if the validation
    fails.
    """
    email_address = EmailAddress(email_address)
    if from_address is not None:
        try:
            from_address = EmailAddress(from_address)
        except AddressFormatError:
            raise FromAddressFormatError

    if check_regex:
        regex_check(email_address)
    if not check_mx:
        return True
    return mx_check(email_address=email_address,
                    from_address=from_address,
                    helo_host=helo_host,
                    smtp_timeout=smtp_timeout,
                    dns_timeout=dns_timeout,
                    debug=debug)


def email_validator(email_address: str, *args, **kwargs):
    try:
        return validate_email_or_fail(email_address, *args, **kwargs)
    except EmailValidationError as er:
        logger.error(f'Validation for {email_address!r} failed: {er}')
        return False


def remove_vietnamese_accent(s):
    s = s.lower()
    s = re.sub('[áàảãạăắằẳẵặâấầẩẫậ]', 'a', s)
    s = re.sub('[éèẻẽẹêếềểễệ]', 'e', s)
    s = re.sub('[óòỏõọôốồổỗộơớờởỡợ]', 'o', s)
    s = re.sub('[íìỉĩị]', 'i', s)
    s = re.sub('[úùủũụưứừửữự]', 'u', s)
    s = re.sub('[ýỳỷỹỵ]', 'y', s)
    s = re.sub('đ', 'd', s)
    s = s.strip()
    s = s.replace(" ", "")
    return s


def validate_email(email) -> bool:
    # email = remove_vietnamese_accent(email)
    try:
        assert re.match(VALID_ADDRESS_REGEXP, email) is not None
    except AssertionError:
        return False
    return True


# if __name__ == '__main__':
#     email = 'leanht@email.com'
#     email = '---tomia@elsanow.io'
#     is_valid = email_validator(email_address=email)
#     print(is_valid)
#     email = no_accent_vietnamese(email)
#     email = "noinfo@elsannow.io" if not validate_email(email) else email
#     print(email)
