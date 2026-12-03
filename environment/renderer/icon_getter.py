import os
from pygame import image, Surface

base_assets_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")

def get_head_from_assets(name: str) -> Surface:
    """ Returns a head (as png) from local assets.
        Only assets from the official Repo are available.
        https://github.com/BattlesnakeOfficial/exporter/tree/main/render/assets"""

    default_path = os.path.join(base_assets_path, "heads/default.png")
    if name is not None:
        image_path = os.path.join(base_assets_path, f"heads/{name}.png")
    else:
        image_path = None

    if image_path is None or not os.path.isfile(image_path):
        image_path = default_path

    surface = image.load(image_path)
    surface = surface.convert_alpha()
    return surface

def get_tail_from_assets(name: str) -> Surface:
    """ Returns a tail (as png) from local assets.
        Only assets from the official Repo are available.
        https://github.com/BattlesnakeOfficial/exporter/tree/main/render/assets"""
    
    default_path = os.path.join(base_assets_path, "tails/default.png")
    
    if name is not None:        
        image_path = os.path.join(base_assets_path, f"tails/{name}.png")
    else:
        image_path = None

    if image_path is None or not os.path.isfile(image_path):
        image_path = default_path

    surface = image.load(image_path)
    surface = surface.convert_alpha()
    return surface



def download_battlesnake_heads():
    # This function downloads all heads and tails from the official battlesnake repo
    # and converts them to png.
    # Start this script with:
    # python -m environment.renderer.icon_getter
    import requests
    from bs4 import BeautifulSoup
    import os
    from tqdm import tqdm
    import cairosvg

    url = "https://play.battlesnake.com/customizations"
    folder_path = 'environment/renderer/assets'

    response = requests.get(url)
    if response.status_code == 200:
        soup = BeautifulSoup(response.content, 'html.parser')
        img_elements = soup.find_all('img', src=lambda x: x and x.startswith('https://media.battlesnake.com/snakes/'))
        head_elements = [img for img in img_elements if img['src'].split('/')[-2] == 'heads']
        tail_elements = [img for img in img_elements if img['src'].split('/')[-2] == 'tails']
        num_heads = len(head_elements)
        num_tails = len(tail_elements)
        print(f"Found {num_heads} heads and {num_tails} tails.")

        for img in tqdm(head_elements + tail_elements):
            img_url = img['src']
            img_name = img_url.split('/')[-1]
            is_head = img_url.split('/')[-2] == 'heads'
            destination_path = os.path.join(folder_path, 'heads' if is_head else 'tails', img_name)
            destination_path_png = destination_path.replace('.svg', '.png')
            img_response = requests.get(img_url)
            if img_response.status_code == 200:
                with open(destination_path, 'wb') as file:
                    file.write(img_response.content)

                # Convert svg to png because pygame can't handle colorful svg
                cairosvg.svg2png(
                    url=destination_path,
                    write_to=destination_path_png,
                    scale=1
                )

                # Remove svg
                os.remove(destination_path)
                
    else:
        print("Failed to load the webpage.")

if __name__ == "__main__":
    download_battlesnake_heads()