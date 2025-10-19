import os
import requests
from http import HTTPStatus
from urllib.parse import urlparse, unquote
from pathlib import PurePosixPath
from dashscope import ImageSynthesis
import dashscope

class ScenarioImageGenerator:
    def __init__(self, api_key):
        self.api_key = api_key
        self.images_dir = 'static/scenario_images'

        # Set dashscope base URL (Beijing region)
        dashscope.base_http_api_url = 'https://dashscope.aliyuncs.com/api/v1'

        # Create images directory if it doesn't exist
        if not os.path.exists(self.images_dir):
            os.makedirs(self.images_dir)

    def generate_image(self, scenario_title, scenario_story, scenario_id):
        """
        Generate an image for a scenario using Qwen Image Plus
        Returns the filename of the saved image
        """
        import sys
        try:
            # Create a prompt based on the scenario
            prompt = self._create_image_prompt(scenario_title, scenario_story)

            print(f"Generating image for scenario {scenario_id}: {scenario_title}", flush=True)
            print(f"DEBUG: Using API key: {self.api_key[:15]}...", file=sys.stderr, flush=True)
            print(f"DEBUG: Prompt: {prompt[:100]}...", file=sys.stderr, flush=True)

            # Generate image using Qwen Image Plus
            response = ImageSynthesis.call(
                api_key=self.api_key,
                model="qwen-image-plus",
                prompt=prompt,
                n=1,
                size='1328*1328',  # Square format - closest to 1024x1024
                prompt_extend=True,
                watermark=False
            )

            print(f"DEBUG: Response status: {response.status_code}", file=sys.stderr, flush=True)
            print(f"DEBUG: Response: {response}", file=sys.stderr, flush=True)

            if response.status_code == HTTPStatus.OK:
                # Download and save the image
                for result in response.output.results:
                    filename = f"scenario_{scenario_id}.png"
                    filepath = os.path.join(self.images_dir, filename)

                    # Download image from URL
                    with open(filepath, 'wb+') as f:
                        f.write(requests.get(result.url).content)

                    print(f"Image generated successfully: {filename}", flush=True)
                    return filename
            else:
                print(f'ERROR: Image generation failed, status_code: {response.status_code}, code: {response.code}, message: {response.message}', file=sys.stderr, flush=True)
                return None

        except Exception as e:
            print(f"ERROR: Exception generating image for scenario {scenario_id}: {e}", file=sys.stderr, flush=True)
            import traceback
            traceback.print_exc()
            return None

    def _create_image_prompt(self, title, story):
        """
        Create a Qwen Image prompt from the scenario title and story
        """
        # Create a prompt for Qwen Image Plus
        prompt = f"""神秘悬疑的黑色电影风格插画，场景：{story[:150]}

风格要求：暗色调，戏剧性光影，神秘氛围，强烈阴影，哑光配色，强调视觉叙事和悬疑感。画面中不要出现任何文字。"""

        return prompt
