"""Check the namespace selected at process startup using a synthetic project."""

import os
import subprocess
import sys
from textwrap import dedent


def test_private_namespace_for_records_and_wallet_payloads():
    script = dedent("""
        import json
        from verus_agent.config import VDXF_NAMESPACE
        from verus_agent.marketplace import VDXF_PRODUCT_NAME
        from verus_agent.mobile import VerusMobileHelper
        from verus_agent.storage import VDXF_STORAGE_CHUNK

        assert VDXF_NAMESPACE["sample_agent"] == "vrsc::sample.agent"
        assert VDXF_NAMESPACE["storage_chunk"] == VDXF_STORAGE_CHUNK == "vrsc::sample.storage.chunk"
        assert VDXF_PRODUCT_NAME == "vrsc::sample.product.name"
        assert VDXF_NAMESPACE["vdxf_type_string"] == "vrsc::data.type.string"

        wallet = VerusMobileHelper()
        purchase = wallet.generate_purchase_link("Sample@", price=1)
        assert json.loads(purchase.data["memo_payload"])["sample_purchase"] is True
        activation = wallet.generate_license_activation_link("Buyer.Sample@")
        assert json.loads(activation.qr_data)["sample_activate"] is True
        access = wallet.generate_model_access_qr("Sample@", "Buyer@")
        assert json.loads(access.qr_data)["sample_model_access"] is True
    """)
    subprocess.run(
        [sys.executable, "-c", script],
        env={**os.environ, "VERUS_APP_NAMESPACE": "sample"},
        check=True,
    )
