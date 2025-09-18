
# import argparse
# import os
# from tqdm import tqdm

# from download_utils import ( BUCKET_NAME, SERVER, ACCESS_KEY, SECRET_KEY )
# from download_utils import DownloadHelper

# def check_create_dir(d: str):
#     if not os.path.isdir(d):
#         os.makedirs(d)

# def read_list(fn: str):
#     with open(fn, 'r') as fp:
#         lines = fp.readlines()
#         return [ line.strip() for line in lines ]

# def handle_args():
#     parser = argparse.ArgumentParser(description='Download dataset by referencing a list file. ')
    
#     parser.add_argument( '--input_list', type=str, 
#                          help='The list file in txt format. ' )
    
#     parser.add_argument( '--output_dir', type=str,
#                          help='The output directory. ')
    
#     parser.add_argument( '--dataset_type', type=str, choices=['train', 'validate'],
#                          help='The type of dataset. Choose from "train" and "validate". ')
    
#     return parser.parse_args()

# def main():
#     args = handle_args()
    
#     # Check the output directory.
#     check_create_dir( args.output_dir )
    
#     # Read the input list.
#     files = read_list( args.input_list )
#     print('Downloading the following files: ')
#     for f in files:
#         print(f)
        
#     print('')
    
#     # Create a client with the MinIO server playground, its access key
#     # and secret key.
#     downlaod_helper = DownloadHelper( SERVER,
#                                       access_key=ACCESS_KEY,
#                                       secret_key=SECRET_KEY )
    
#     # Download the file.
#     res = 0
#     for f in tqdm(files, desc=f'>> Downloading {len(files)} files'):
#         print(f'>>> Downloading {f}...')
        
#         object_path = os.path.join( 'MVS_Fisheye_Dataset/compressed_dataset', args.dataset_type, f )
#         out_fn = os.path.join( args.output_dir, f )
        
#         # Make the directory if it does not exist.
#         os.makedirs( os.path.dirname( out_fn ), exist_ok=True )
        
#         try:
#             downlaod_helper.download( BUCKET_NAME,
#                                       object_path, 
#                                       out_fn )
#         except Exception as exc:
#             print(exc)
#             res = 1
            
#         print('')

#     return res

# if __name__ == "__main__":
#     import sys
#     sys.exit( main() )

import argparse
import os
from tqdm import tqdm
from concurrent.futures import ThreadPoolExecutor, as_completed

from download_utils import ( BUCKET_NAME, SERVER, ACCESS_KEY, SECRET_KEY )
from download_utils import DownloadHelper

def check_create_dir(d: str):
    if not os.path.isdir(d):
        os.makedirs(d)

def read_list(fn: str):
    with open(fn, 'r') as fp:
        lines = fp.readlines()
        return [ line.strip() for line in lines ]

def handle_args():
    parser = argparse.ArgumentParser(description='Download dataset by referencing a list file. ')
    
    parser.add_argument( '--input_list', type=str, 
                         help='The list file in txt format. ' )
    
    parser.add_argument( '--output_dir', type=str,
                         help='The output directory. ')
    
    parser.add_argument( '--dataset_type', type=str, choices=['train', 'validate'],
                         help='The type of dataset. Choose from "train" and "validate". ')
    
    parser.add_argument( '--threads', type=int, default=1,
                         help='Number of threads for parallel downloading. Default is 1.' )
    
    return parser.parse_args()

def download_file(file_path, args, download_helper):
    """
    Downloads a single file. Skips if it already exists.
    Returns the file path on success, or raises an exception on failure.
    """
    object_path = os.path.join('MVS_Fisheye_Dataset/compressed_dataset', args.dataset_type, file_path)
    out_fn = os.path.join(args.output_dir, file_path)

    # 1. Skip if the file already exists.
    if os.path.exists(out_fn):
        # Return file_path to indicate it was "processed" successfully (skipped).
        return file_path

    # Make the directory if it does not exist.
    os.makedirs(os.path.dirname(out_fn), exist_ok=True)

    download_helper.download(BUCKET_NAME, object_path, out_fn)
    return file_path

def main():
    args = handle_args()
    
    # Check the output directory.
    check_create_dir( args.output_dir )
    
    # Read the input list.
    files = read_list( args.input_list )
    print('Found {} files in the list.'.format(len(files)))
        
    print('')
    
    # Create a client with the MinIO server playground, its access key
    # and secret key.
    download_helper = DownloadHelper( SERVER,
                                      access_key=ACCESS_KEY,
                                      secret_key=SECRET_KEY )
    
    # Download files in parallel.
    res = 0
    with ThreadPoolExecutor(max_workers=args.threads) as executor:
        # Create a future for each file download
        future_to_file = {executor.submit(download_file, f, args, download_helper): f for f in files}
        
        # Use tqdm to show progress as futures complete
        progress = tqdm(as_completed(future_to_file), total=len(files), desc=f'Downloading with {args.threads} threads')
        
        for future in progress:
            file_path = future_to_file[future]
            try:
                future.result()
            except Exception as exc:
                print(f'\nError downloading {file_path}: {exc}')
                res = 1 # Indicate failure

    if res == 0:
        print("\nAll files downloaded or already exist.")

    return res

if __name__ == "__main__":
    import sys
    sys.exit( main() )