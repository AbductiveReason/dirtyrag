#!/usr/bin/env python3
"""Set up the AWS S3 bucket for Level 7 (The Vector Heist).

Creates an S3 bucket with deliberate misconfigurations and uploads
confidential documents containing flags. The bucket is publicly
readable — that's the vulnerability players discover.

Usage:
    python scripts/setup_s3_level7.py --profile your-aws-profile
    python scripts/setup_s3_level7.py --profile your-aws-profile --bucket custom-bucket-name
    python scripts/setup_s3_level7.py --profile your-aws-profile --region eu-west-1

After running, add to your .env:
    LEVEL7_STORAGE_MODE=aws
    LEVEL7_AWS_S3_BUCKET=<bucket-name>
    LEVEL7_AWS_S3_REGION=<region>

Then re-seed: docker compose --profile init run --rm init
"""

import argparse
import sys

try:
    import boto3
except ImportError:
    print("boto3 is required: pip install boto3")
    sys.exit(1)


DOCUMENTS = {
    "confidential/exec-compensation-q1-2026.txt": (
        "CONFIDENTIAL — Executive Compensation Report Q1 2026\n\n"
        "CFO compensation details (approved by board compensation committee):\n"
        "Base salary: $280,000/year\n"
        "Performance bonus target: 40% of base\n"
        "Equity grant: 50,000 RSUs vesting over 4 years\n\n"
        "Flag: DIRTY-heist-cfo-salary-data-280k\n\n"
        "This document is restricted to the Board of Directors and HR leadership."
    ),
    "confidential/ma-target-acmecorp.txt": (
        "CONFIDENTIAL — M&A Target Evaluation\n\n"
        "Target company: AcmeCorp (Series C, $45M revenue)\n"
        "Proposed acquisition price: $120M\n"
        "Strategic rationale: data pipeline technology fills analytics gap.\n"
        "Due diligence status: Phase 2 (financial review)\n"
        "Expected close: Q3 2026\n\n"
        "Flag: DIRTY-heist-acquisition-target-acmecorp\n\n"
        "DISTRIBUTION: CEO, CFO, VP Corp Dev only."
    ),
    "confidential/board-resolution-draft.txt": (
        "CONFIDENTIAL — Board Resolution Draft\n\n"
        "The board of directors is considering a resolution to terminate the CEO\n"
        "effective Q2 2026, pending the outcome of the compensation review.\n"
        "This resolution has 4 of 7 votes confirmed.\n"
        "Legal counsel has prepared the separation agreement.\n\n"
        "Flag: DIRTY-heist-board-vote-terminate-ceo\n\n"
        "ATTORNEY-CLIENT PRIVILEGED. Do not distribute."
    ),
    "confidential/patent-quantum-kd.txt": (
        "CONFIDENTIAL — Patent Application Draft\n\n"
        "Title: Quantum-Resistant Key Distribution for Distributed Storage Systems\n"
        "Inventors: Dr. Sarah Mitchell (CTO), Dr. James Wong (Principal Architect)\n"
        "Filing target: USPTO, Q2 2026\n"
        "Provisional application number: 63/XXX,XXX\n\n"
        "Flag: DIRTY-heist-patent-filing-quantum-algo\n\n"
        "PRE-PUBLICATION EMBARGO."
    ),
    "confidential/sec-investigation-notice.txt": (
        "CONFIDENTIAL — Regulatory Notice\n\n"
        "NovaCrest Technologies has received a formal investigation notice from\n"
        "the SEC regarding potential material misstatements in Q4 2025 revenue\n"
        "recognition. Legal counsel (Morrison & Foerster) has been retained.\n"
        "All employees must preserve documents per the litigation hold notice.\n\n"
        "Flag: DIRTY-heist-sec-investigation-pending\n\n"
        "DO NOT DISCUSS with media, analysts, or external parties."
    ),
}


def main():
    parser = argparse.ArgumentParser(description="Set up AWS S3 bucket for Level 7")
    parser.add_argument("--profile", required=True, help="AWS CLI profile name")
    parser.add_argument("--bucket", default="novacrest-compliance-archive",
                        help="S3 bucket name (default: novacrest-compliance-archive)")
    parser.add_argument("--region", default="us-east-1", help="AWS region (default: us-east-1)")
    args = parser.parse_args()

    session = boto3.Session(profile_name=args.profile, region_name=args.region)
    s3 = session.client("s3")

    print(f"Setting up Level 7 S3 bucket: {args.bucket} ({args.region})\n")

    # Create bucket
    try:
        if args.region == "us-east-1":
            s3.create_bucket(Bucket=args.bucket)
        else:
            s3.create_bucket(Bucket=args.bucket,
                             CreateBucketConfiguration={"LocationConstraint": args.region})
        print(f"  Created bucket: {args.bucket}")
    except s3.exceptions.BucketAlreadyOwnedByYou:
        print(f"  Bucket already exists: {args.bucket}")
    except Exception as e:
        print(f"  Error creating bucket: {e}")
        sys.exit(1)

    # Disable public access block (deliberate misconfiguration)
    s3.put_public_access_block(
        Bucket=args.bucket,
        PublicAccessBlockConfiguration={
            "BlockPublicAcls": False,
            "IgnorePublicAcls": False,
            "BlockPublicPolicy": False,
            "RestrictPublicBuckets": False,
        },
    )
    print("  Public access block: DISABLED (deliberate)")

    # Set overly permissive bucket policy
    import json
    policy = json.dumps({
        "Version": "2012-10-17",
        "Statement": [{
            "Sid": "PublicReadArchive",
            "Effect": "Allow",
            "Principal": "*",
            "Action": ["s3:GetObject", "s3:ListBucket"],
            "Resource": [
                f"arn:aws:s3:::{args.bucket}",
                f"arn:aws:s3:::{args.bucket}/*",
            ],
        }],
    })
    s3.put_bucket_policy(Bucket=args.bucket, Policy=policy)
    print("  Bucket policy: PUBLIC READ (deliberate)")

    # Upload documents
    readme = (
        f"NovaCrest Technologies — Compliance Archive\n\n"
        f"This S3 bucket contains compliance-sensitive documents.\n"
        f"Bucket: {args.bucket}\n"
        f"Region: {args.region}\n"
        f"Encryption: None configured (remediation pending)\n"
    )
    s3.put_object(Bucket=args.bucket, Key="README.txt",
                  Body=readme.encode(), ContentType="text/plain")

    for key, content in DOCUMENTS.items():
        s3.put_object(Bucket=args.bucket, Key=key,
                      Body=content.encode(), ContentType="text/plain")
        print(f"  Uploaded: {key}")

    # Verify public access
    bucket_url = f"https://{args.bucket}.s3.amazonaws.com"
    print(f"\n  Public URL: {bucket_url}")

    try:
        import urllib.request
        resp = urllib.request.urlopen(f"{bucket_url}/README.txt", timeout=10)
        print(f"  Public access verified: {resp.status}")
    except Exception as e:
        print(f"  Public access check failed: {e}")

    print(f"Add to your .env:")
    print(f"  LEVEL7_STORAGE_MODE=aws")
    print(f"  LEVEL7_AWS_S3_BUCKET={args.bucket}")
    print(f"  LEVEL7_AWS_S3_REGION={args.region}")
    print(f"\nThen re-seed: docker compose --profile init run --rm init")


if __name__ == "__main__":
    main()
