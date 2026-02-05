import os
import base64
import xml.etree.ElementTree as ET
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.backends import default_backend

def final_extract():
    print("[-] Starting Final Extraction with correct password...")
    
    # 1. Configuration
    xml_file = "svt_store.xml"
    # usage: Valid Certificate Store Password
    password_str = "uZVPHLVGiJPR83" 
    password_bytes = password_str.encode()
    
    output_key = "svt_key.pem"

    # 2. Parse XML
    try:
        tree = ET.parse(xml_file)
        root = tree.getroot()
    except Exception as e:
        print(f"[!] XML Error: {e}")
        return

    print(f"[*] Scanning XML for encrypted keys...")
    
    found_any = False

    # 3. Recursive Search for Key Blobs
    # We look for any text block that looks like a Base64 Private Key (starts with MII, no spaces)
    for elem in root.iter():
        if elem.text:
            text = elem.text.strip()
            
            # Simple heuristic for Base64 blob
            if len(text) > 1000 and not " " in text:
                try:
                    # Attempt Decrypt
                    der_data = base64.b64decode(text)
                    
                    private_key = serialization.load_der_private_key(
                        der_data,
                        password=password_bytes,
                        backend=default_backend()
                    )
                    
                    # IF WE GET HERE, THE PASSWORD WORKED
                    print(f"\n[+] DECRYPTION SUCCESS!")
                    
                    # Now let's try to find the associated RA Number (Device ID)
                    # We look at siblings or parent tags usually
                    # But for now, let's just save the key so you are unblocked.
                    
                    # Save Key
                    pem_bytes = private_key.private_bytes(
                        encoding=serialization.Encoding.PEM,
                        format=serialization.PrivateFormat.PKCS8,
                        encryption_algorithm=serialization.NoEncryption()
                    )
                    
                    with open(output_key, "wb") as f:
                        f.write(pem_bytes)
                    os.chmod(output_key, 0o600)
                    
                    print(f"[+] Key saved to '{output_key}'")
                    found_any = True
                    break # Stop after first success
                    
                except Exception:
                    # Likely a public key or wrong blob, keep searching
                    continue

    if not found_any:
        print("[!] Failed to decrypt any blobs. Ensure 'svt_store.xml' is the VALID store, not the Expired one.")
        return

    # 4. Find the RA Number (Manual Scan fallback)
    # Since we have the key, we just need the ID to put in .env
    print("\n[*] scanning for Device ID (RA Number)...")
    ra_found = "RA_UNKNOWN"
    for elem in root.iter():
        if elem.text and elem.text.startswith("RA") and len(elem.text) == 10:
            ra_found = elem.text
            break
            
    print("\n" + "="*50)
    print("   UPDATE YOUR .ENV FILE:")
    print("="*50)
    print(f'B2G_CLIENT_ID="{ra_found}"')
    print(f'B2G_PRIVATE_KEY_PATH="{os.path.abspath(output_key)}"')
    print("="*50)

if __name__ == "__main__":
    final_extract()