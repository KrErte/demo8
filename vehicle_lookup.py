#!/usr/bin/env python3
"""
Norwegian Vehicle Information Lookup
=====================================
Queries the Statens vegvesen (Norwegian Public Roads Administration) API
to retrieve technical vehicle information by registration number.

API Documentation: https://autosys-kjoretoy-api.atlas.vegvesen.no/api-ui/index-enkeltoppslag.html
API Key Request: https://www.vegvesen.no/fag/teknologi/apne-data/et-utvalg-apne-data/api-for-tekniske-kjoretoyopplysninger/
"""

import os
import sys
import json
import argparse
from typing import Optional
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError


# API Configuration
API_BASE_URL = "https://akfab.no/enkeltoppslag/kjoretoy/kjennemerke"


def get_api_key() -> Optional[str]:
    """Get API key from environment variable or .env file."""
    api_key = os.environ.get("SVV_API_KEY")

    if not api_key:
        env_file = os.path.join(os.path.dirname(__file__), ".env")
        if os.path.exists(env_file):
            with open(env_file, "r") as f:
                for line in f:
                    line = line.strip()
                    if line.startswith("SVV_API_KEY="):
                        api_key = line.split("=", 1)[1].strip().strip('"\'')
                        break

    return api_key


def lookup_vehicle(registration_number: str, api_key: str) -> dict:
    """
    Look up vehicle information by registration number.

    Args:
        registration_number: Norwegian vehicle registration number (e.g., "VH98912")
        api_key: Statens vegvesen API key

    Returns:
        Dictionary containing vehicle information

    Raises:
        HTTPError: If the API request fails
        URLError: If there's a network error
    """
    # Clean and format the registration number
    reg_num = registration_number.upper().replace(" ", "")

    url = f"{API_BASE_URL}/{reg_num}"

    headers = {
        "SVV-Authorization": f"Apikey {api_key}",
        "Accept": "application/json",
        "User-Agent": "VehicleLookup/1.0"
    }

    request = Request(url, headers=headers)

    with urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def format_vehicle_info(data: dict) -> str:
    """Format vehicle data for display."""
    lines = []
    lines.append("=" * 60)
    lines.append("KJØRETØYOPPLYSNINGER / VEHICLE INFORMATION")
    lines.append("=" * 60)

    # Try to extract common fields from the response
    # The actual structure depends on the API response

    if "kjoretoyId" in data:
        kid = data["kjoretoyId"]
        if "kjennemerke" in kid:
            lines.append(f"Registreringsnummer: {kid['kjennemerke']}")
        if "understellsnummer" in kid:
            lines.append(f"Understellsnummer (VIN): {kid['understellsnummer']}")

    if "forstegangsregistrering" in data:
        reg = data["forstegangsregistrering"]
        if "registrertForstegangNorgeDato" in reg:
            lines.append(f"Første registrering i Norge: {reg['registrertForstegangNorgeDato']}")

    if "godkjenning" in data:
        godkj = data["godkjenning"]
        if "tekniskGodkjenning" in godkj:
            tg = godkj["tekniskGodkjenning"]
            if "tekniskeData" in tg:
                td = tg["tekniskeData"]

                # General info
                if "generelt" in td:
                    gen = td["generelt"]
                    if "merke" in gen:
                        lines.append(f"Merke: {gen['merke'][0]['merke'] if isinstance(gen['merke'], list) else gen['merke']}")
                    if "handelsbetegnelse" in gen:
                        lines.append(f"Modell: {gen['handelsbetegnelse'][0] if isinstance(gen['handelsbetegnelse'], list) else gen['handelsbetegnelse']}")
                    if "tekniskKode" in gen:
                        lines.append(f"Kjøretøytype: {gen['tekniskKode'].get('kodeNavn', gen['tekniskKode'].get('kodeVerdi', 'N/A'))}")

                # Motor info
                if "motorOgDrivverk" in td:
                    motor = td["motorOgDrivverk"]
                    if "motor" in motor and motor["motor"]:
                        m = motor["motor"][0] if isinstance(motor["motor"], list) else motor["motor"]
                        if "drivstoff" in m and m["drivstoff"]:
                            fuel = m["drivstoff"][0] if isinstance(m["drivstoff"], list) else m["drivstoff"]
                            if "drivstoffKode" in fuel:
                                lines.append(f"Drivstoff: {fuel['drivstoffKode'].get('kodeNavn', fuel['drivstoffKode'].get('kodeVerdi', 'N/A'))}")
                        if "slagvolum" in m:
                            lines.append(f"Slagvolum: {m['slagvolum']} cm³")
                        if "maksNettoEffekt" in m:
                            lines.append(f"Effekt: {m['maksNettoEffekt']} kW")

                # Weight info
                if "vekter" in td:
                    vekt = td["vekter"]
                    if "egenvekt" in vekt:
                        lines.append(f"Egenvekt: {vekt['egenvekt']} kg")
                    if "tillattTotalvekt" in vekt:
                        lines.append(f"Tillatt totalvekt: {vekt['tillattTotalvekt']} kg")

                # Dimensions
                if "dimensjoner" in td:
                    dim = td["dimensjoner"]
                    if "lengde" in dim:
                        lines.append(f"Lengde: {dim['lengde']} mm")
                    if "bredde" in dim:
                        lines.append(f"Bredde: {dim['bredde']} mm")

    # Periodic inspection info
    if "periodiskKjoretoyKontroll" in data:
        pkk = data["periodiskKjoretoyKontroll"]
        if "sistGodkjent" in pkk:
            lines.append(f"Sist EU-kontroll: {pkk['sistGodkjent']}")
        if "kontrollfrist" in pkk:
            lines.append(f"Neste EU-kontroll: {pkk['kontrollfrist']}")

    lines.append("=" * 60)

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="Look up Norwegian vehicle information by registration number",
        epilog="Example: python vehicle_lookup.py VH98912"
    )
    parser.add_argument(
        "registration_number",
        help="Norwegian vehicle registration number (e.g., VH98912)"
    )
    parser.add_argument(
        "--api-key",
        help="Statens vegvesen API key (or set SVV_API_KEY environment variable)"
    )
    parser.add_argument(
        "--raw",
        action="store_true",
        help="Output raw JSON response"
    )

    args = parser.parse_args()

    # Get API key
    api_key = args.api_key or get_api_key()

    if not api_key:
        print("Error: No API key provided.", file=sys.stderr)
        print("", file=sys.stderr)
        print("You need an API key from Statens vegvesen to use this service.", file=sys.stderr)
        print("", file=sys.stderr)
        print("Options:", file=sys.stderr)
        print("  1. Set the SVV_API_KEY environment variable", file=sys.stderr)
        print("  2. Create a .env file with SVV_API_KEY=your_key", file=sys.stderr)
        print("  3. Use --api-key YOUR_KEY argument", file=sys.stderr)
        print("", file=sys.stderr)
        print("Request an API key at:", file=sys.stderr)
        print("  https://www.vegvesen.no/fag/teknologi/apne-data/et-utvalg-apne-data/api-for-tekniske-kjoretoyopplysninger/", file=sys.stderr)
        sys.exit(1)

    try:
        print(f"Looking up vehicle: {args.registration_number.upper()}...", file=sys.stderr)
        data = lookup_vehicle(args.registration_number, api_key)

        if args.raw:
            print(json.dumps(data, indent=2, ensure_ascii=False))
        else:
            print(format_vehicle_info(data))

    except HTTPError as e:
        if e.code == 401:
            print("Error: Invalid API key", file=sys.stderr)
        elif e.code == 404:
            print(f"Error: Vehicle not found: {args.registration_number}", file=sys.stderr)
        elif e.code == 429:
            print("Error: Rate limit exceeded. Try again later.", file=sys.stderr)
        else:
            print(f"HTTP Error {e.code}: {e.reason}", file=sys.stderr)
        sys.exit(1)

    except URLError as e:
        print(f"Network error: {e.reason}", file=sys.stderr)
        sys.exit(1)

    except json.JSONDecodeError:
        print("Error: Invalid response from API", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
