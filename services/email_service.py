
import logging

import httpx

from core.config import settings


logger = logging.getLogger(__name__)


BREVO_API_URL = "https://api.brevo.com/v3/smtp/email"


async def send_otp_email(
    recipient_email: str,
    otp: str
) -> bool:

    headers = {
        "accept": "application/json",
        "api-key": settings.BREVO_API_KEY.strip(),
        "content-type": "application/json"
    }

    payload = {

        "sender": {
            "name": settings.BREVO_SENDER_NAME,
            "email": settings.BREVO_SENDER_EMAIL
        },

        "to": [
            {
                "email": recipient_email
            }
        ],

        "subject": "Verify Your ElectroShop Account",

        "htmlContent": f"""
            <html>
                <body>
                    <h2>Welcome to Ganaraj Electronics!</h2>

                    <p>Your email verification OTP is:</p>

                    <h1>{otp}</h1>

                    <p>This OTP is valid for 5 minutes.</p>

                    <p>Please do not share this OTP.</p>
                </body>
            </html>
        """
    }

    try:

        async with httpx.AsyncClient(timeout=15.0) as client:

            response = await client.post(
                BREVO_API_URL,
                headers=headers,
                json=payload
            )

            response.raise_for_status()

        logger.info(
            "OTP email sent successfully to %s",
            recipient_email
        )

        return True

    except httpx.HTTPStatusError:

        logger.exception(
            "Brevo rejected OTP email request for %s",
            recipient_email
        )

        return False

    except httpx.RequestError:

        logger.exception(
            "Failed to connect to Brevo API"
        )

        return False
