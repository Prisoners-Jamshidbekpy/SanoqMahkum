import argparse
import json
import mimetypes
import os
from datetime import datetime, timedelta
from pathlib import Path

import requests
from requests.auth import HTTPDigestAuth

USER_INFO_ENDPOINT = "/ISAPI/AccessControl/UserInfo/Record?format=json"
FACE_DATA_ENDPOINT = "/ISAPI/Intelligent/FDLib/FaceDataRecord?format=json"
DEFAULT_IMAGE_PATH = Path(__file__).resolve().parent / "prisoner.jpg"


def env(name: str, default: str | None = None) -> str | None:
    value = os.getenv(name)
    if value is None or value == "":
        return default
    return value


def build_base_url(host: str, use_https: bool) -> str:
    scheme = "https" if use_https else "http"
    return f"{scheme}://{host.strip().rstrip('/')}"


def request_json(
    session: requests.Session,
    method: str,
    url: str,
    payload: dict,
) -> requests.Response:
    response = session.request(method=method, url=url, json=payload, timeout=30, verify=False)
    print(f"\n{method} {url}")
    print("status:", response.status_code)
    print("response:", response.text)
    response.raise_for_status()
    return response


def add_person(
    session: requests.Session,
    base_url: str,
    employee_no: str,
    name: str,
    gender: str,
    begin_time: str,
    end_time: str,
) -> None:
    payload = {
        "UserInfo": {
            "employeeNo": employee_no,
            "name": name,
            "userType": "normal",
            "gender": gender,
            "localUIRight": False,
            "userVerifyMode": "",
            "Valid": {
                "enable": True,
                "beginTime": begin_time,
                "endTime": end_time,
                "timeType": "local",
            },
        }
    }
    request_json(session, "POST", f"{base_url}{USER_INFO_ENDPOINT}", payload)


def upload_face_by_url(
    session: requests.Session,
    base_url: str,
    employee_no: str,
    face_url: str,
    fdid: str,
) -> None:
    payload = {
        "faceLibType": "blackFD",
        "FDID": fdid,
        "FPID": employee_no,
        "faceURL": face_url,
    }
    request_json(session, "POST", f"{base_url}{FACE_DATA_ENDPOINT}", payload)


def upload_face_by_file(
    session: requests.Session,
    base_url: str,
    employee_no: str,
    image_path: Path,
    fdid: str,
) -> None:
    mime_type, _ = mimetypes.guess_type(image_path.name)
    if mime_type is None:
        mime_type = "image/jpeg"

    face_meta = {
        "faceLibType": "blackFD",
        "FDID": fdid,
        "FPID": employee_no,
    }

    with image_path.open("rb") as image_file:
        image_bytes = image_file.read()

    for image_field_name in ("FaceImage", "img"):
        files = {
            "FaceDataRecord": (None, json.dumps(face_meta), "application/json"),
            image_field_name: (image_path.name, image_bytes, mime_type),
        }
        response = session.post(
            f"{base_url}{FACE_DATA_ENDPOINT}",
            files=files,
            timeout=60,
            verify=False,
        )
        print(f"\nPOST {base_url}{FACE_DATA_ENDPOINT}")
        print("image_field_name:", image_field_name)
        print("status:", response.status_code)
        print("response:", response.text)

        if response.ok and "error" not in response.text.lower():
            return

    raise RuntimeError("Face upload failed with both multipart field names: FaceImage and img")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Send test person info and optional face image to Hikvision face terminal.",
    )
    parser.add_argument("--host", default=env("HIK_HOST"), help="Device host, e.g. 192.168.88.234")
    parser.add_argument("--username", default=env("HIK_USERNAME", "admin"))
    parser.add_argument("--password", default=env("HIK_PASSWORD"))
    parser.add_argument("--https", action="store_true", default=env("HIK_HTTPS", "0") == "1")
    parser.add_argument("--employee-no", default=env("HIK_EMPLOYEE_NO", "95"))
    parser.add_argument("--name", default=env("HIK_NAME", "Test User"))
    parser.add_argument(
        "--gender",
        default=env("HIK_GENDER", "male"),
        choices=["male", "female", "unknown"],
    )
    parser.add_argument("--fdid", default=env("HIK_FDID", "1"))
    parser.add_argument(
        "--image-path",
        type=Path,
        default=Path(env("HIK_IMAGE_PATH")) if env("HIK_IMAGE_PATH") else DEFAULT_IMAGE_PATH,
        help="Local face image path (.jpg/.jpeg/.png, preferably < 200 KB)",
    )
    parser.add_argument(
        "--face-url",
        default=env("HIK_FACE_URL"),
        help="Public image URL. Used if image-path is not provided.",
    )
    parser.add_argument(
        "--begin-time",
        default=env("HIK_BEGIN_TIME", datetime.now().strftime("%Y-%m-%dT00:00:00")),
    )
    parser.add_argument(
        "--end-time",
        default=env(
            "HIK_END_TIME",
            (datetime.now() + timedelta(days=3650)).strftime("%Y-%m-%dT23:59:59"),
        ),
    )
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if not args.host:
        parser.error("--host yoki HIK_HOST berilishi kerak")
    if not args.password:
        parser.error("--password yoki HIK_PASSWORD berilishi kerak")

    if args.image_path and not args.image_path.exists():
        parser.error(f"Image file not found: {args.image_path}")

    requests.packages.urllib3.disable_warnings()  # type: ignore[attr-defined]

    session = requests.Session()
    session.auth = HTTPDigestAuth(args.username, args.password)
    session.headers.update({"Accept": "application/json"})

    base_url = build_base_url(args.host, args.https)

    print("Target device:", base_url)
    print("Employee No:", args.employee_no)
    print("Name:", args.name)

    add_person(
        session=session,
        base_url=base_url,
        employee_no=args.employee_no,
        name=args.name,
        gender=args.gender,
        begin_time=args.begin_time,
        end_time=args.end_time,
    )

    if args.image_path:
        upload_face_by_file(
            session=session,
            base_url=base_url,
            employee_no=args.employee_no,
            image_path=args.image_path,
            fdid=args.fdid,
        )
    elif args.face_url:
        upload_face_by_url(
            session=session,
            base_url=base_url,
            employee_no=args.employee_no,
            face_url=args.face_url,
            fdid=args.fdid,
        )
    else:
        print("\nFace upload skipped: --image-path yoki --face-url berilmadi.")

    print("\nDone.")


if __name__ == "__main__":
    main()


"""
    {
  "device": {
    "host": "192.168.88.234",
    "username": "admin",
    "password": "YOUR_PASSWORD",
    "https": true,
    "fdid": "1"
  },
  "person": {
    "employeeNo": "999001",
    "name": "Mahkum Test",
    "gender": "male",
    "userType": "normal",
    "localUIRight": false,
    "userVerifyMode": "",
    "valid": {
      "enable": true,
      "beginTime": "2026-04-23T00:00:00",
      "endTime": "2036-04-22T23:59:59",
      "timeType": "local"
    }
  },
  "face": {
    "imagePath": "tests/HicvisionFaceID/prisoner.jpg"
  },
  "meta": {
    "source": "backend-test",
    "note": "test upload for Hikvision face terminal"
  }
}

"""
