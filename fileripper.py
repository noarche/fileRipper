import os
import requests
import hashlib
from tqdm import tqdm
import argparse
from urllib.parse import urlparse
from requests.exceptions import RequestException
from colorama import Fore, Style, init
from fake_useragent import UserAgent
from concurrent.futures import ThreadPoolExecutor

SAVE_DIRECTORY = "./downloads"

def calculate_hash(filepath):
    """Calculate the MD5 hash of a file."""
    hash_md5 = hashlib.md5()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_md5.update(chunk)
    return hash_md5.hexdigest()

def get_random_user_agent():
    """Return a random user agent string."""
    ua = UserAgent()
    return ua.random

def download_file(url, save_path, proxy=None):
    """Download a file from the given URL with optional proxy."""
    try:
        parsed_url = urlparse(url)
        original_filename = os.path.basename(parsed_url.path) or "downloaded_file"
        name, extension = os.path.splitext(original_filename)
        filepath = os.path.join(save_path, original_filename)

        os.makedirs(save_path, exist_ok=True)

        # Set headers with a random user agent
        headers = {
            "User-Agent": get_random_user_agent()
        }

        proxies = {"http": proxy, "https": proxy} if proxy else None

        with requests.get(url, stream=True, proxies=proxies, headers=headers) as response:
            response.raise_for_status()
            total_size = int(response.headers.get('content-length', 0))
            chunk_size = 128 * 1024

            with open(filepath, 'wb') as file:
                for chunk in response.iter_content(chunk_size=chunk_size):
                    file.write(chunk)

        # Calculate hash and rename the file with the hash before the extension
        file_hash = calculate_hash(filepath)
        new_filename = f"{name}.{file_hash}{extension}"
        new_filepath = os.path.join(save_path, new_filename)
        os.rename(filepath, new_filepath)

        return new_filepath
    except RequestException as e:
        print(Fore.RED + f"Error downloading file from {url}: {e}" + Style.RESET_ALL)
        return None

def download_worker(url, save_path, proxy, progress_bar):
    """Worker function for downloading files in threads."""
    result = download_file(url, save_path, proxy)
    progress_bar.update(1)
    return result

def download_from_list(file_path, num_threads, proxy=None):
    """Download multiple files from a list of URLs using thread pooling."""
    if not os.path.isfile(file_path):
        print(Fore.RED + f"Error: File '{file_path}' does not exist." + Style.RESET_ALL)
        return

    save_path = os.path.join(SAVE_DIRECTORY, os.path.splitext(os.path.basename(file_path))[0])
    os.makedirs(save_path, exist_ok=True)

    with open(file_path, 'r') as file:
        urls = [line.strip() for line in file if line.strip()]

    total_links = len(urls)
    if total_links == 0:
        print(Fore.RED + "Error: No valid URLs found in the file." + Style.RESET_ALL)
        return

    print(Fore.YELLOW + f"Starting downloads for {total_links} URLs using {num_threads} threads..." + Style.RESET_ALL)
    with tqdm(total=total_links, desc="Overall Progress", unit="files", colour="blue") as progress_bar:
        with ThreadPoolExecutor(max_workers=num_threads) as executor:
            for url in urls:
                executor.submit(download_worker, url, save_path, proxy, progress_bar)

    print(Fore.GREEN + f"All downloads completed. Files saved in: {save_path}" + Style.RESET_ALL)

def display_help():
    """Display a quick help message."""
    print(Fore.BLUE + "Welcome to the File Downloader! Alternative to Curl or Wget for indivual files." + Style.RESET_ALL)
    print(Fore.YELLOW + """
Usage:
  - Enter a URL to download a file.
  - Use the '-list <file_path>' argument to download multiple files from a text file.
  - Use the '-tor' argument to enable TOR proxy (127.0.0.1:9150).
  - Use the '-i2p' argument to enable I2P proxy (127.0.0.1:4444).
  - Type 'exit' to quit the program.
    """ + Style.RESET_ALL)

def main():
    """Main function to handle user input and download files."""
    init(autoreset=True)
    parser = argparse.ArgumentParser(
        description="Download files with optional proxy support."
    )
    parser.add_argument(
        "-tor",
        action="store_true",
        help="Use 127.0.0.1:9150 as proxy for downloading files",
    )
    parser.add_argument(
        "-i2p",
        action="store_true",
        help="Use 127.0.0.1:4444 as proxy for downloading files",
    )
    parser.add_argument(
        "-list",
        metavar="file_path",
        type=str,
        help="Path to a text file containing URLs to download",
    )
    args = parser.parse_args()

    proxy = None
    if args.tor:
        proxy = "socks5h://127.0.0.1:9150"
    elif args.i2p:
        proxy = "http://127.0.0.1:4444"

    if args.list:
        num_threads = int(input(Fore.CYAN + "Enter the number of threads to use: " + Style.RESET_ALL))
        download_from_list(args.list, num_threads, proxy)
    else:
        display_help()
        while True:
            url = input(Fore.CYAN + "Enter the URL of the file to download (or type 'exit' to quit): " + Style.RESET_ALL)
            if url.lower() == 'exit':
                print(Fore.BLUE + "Goodbye!" + Style.RESET_ALL)
                break

            if url.strip():
                download_file(url.strip(), SAVE_DIRECTORY, proxy)
            else:
                print(Fore.RED + "URL cannot be empty." + Style.RESET_ALL)

if __name__ == "__main__":
    main()
