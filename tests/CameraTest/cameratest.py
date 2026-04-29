from pathlib import Path

import requests

URL = "https://api.e-sanoq.uz/uz/api/v1/cameras/event/"
IMAGE_PATH = Path(__file__).resolve().parent / "prisoner.jpg"

xml_payload = """<?xml version="1.0" encoding="UTF-8"?>
<EventNotificationAlert version="2.0" xmlns="http://www.hikvision.com/ver20/XMLSchema">
    <ipAddress>192.168.88.230</ipAddress>
    <portNo>443</portNo>
    <protocol>HTTPS</protocol>
    <macAddress>50:e5:38:d8:b5:b2</macAddress>
    <channelID>1</channelID>
    <dateTime>2026-04-29T10:18:01+08:00</dateTime>
    <activePostCount>1</activePostCount>
    <eventType>fielddetection</eventType>
    <eventState>active</eventState>
    <eventDescription>fielddetection alarm</eventDescription>
    <DetectionRegionList>
        <DetectionRegionEntry>
            <regionID>1</regionID>
            <sensitivityLevel>50</sensitivityLevel>
            <detectionTarget>human</detectionTarget>
            <TargetRect>
                <X>0.527</X>
                <Y>0.911</Y>
                <width>0.023</width>
                <height>0.062</height>
            </TargetRect>
        </DetectionRegionEntry>
    </DetectionRegionList>
    <channelName>Camera 01</channelName>
    <detectionPictureTransType>binary</detectionPictureTransType>
    <detectionPicturesNumber>1</detectionPicturesNumber>
    <isDataRetransmission>false</isDataRetransmission>
</EventNotificationAlert>
"""

with open(IMAGE_PATH, "rb") as image_file:
    files = {
        "fielddetection": (None, xml_payload, "application/xml"),
        "intrusionImage": (IMAGE_PATH.name, image_file, "image/jpeg"),
    }

    response = requests.post(URL, files=files, timeout=30)

print("Status:", response.status_code)
print("Response:", response.text)
