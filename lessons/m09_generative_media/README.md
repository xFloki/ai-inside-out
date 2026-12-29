# Module 9: Generative media

Images, audio and video: latent spaces, GANs and diffusion. Each lesson has runnable code here and an interactive page on the site.

| Lesson | You will understand | Page |
| --- | --- | --- |
| [l01_autoencoders_vae](l01_autoencoders_vae/) | Latent spaces. | [Autoencoders and VAEs](https://xfloki.github.io/ai-inside-out/generative-media/autoencoders-vae/) |
| [l02_gans](l02_gans/) | Generator versus discriminator, and why training is unstable. | [GANs](https://xfloki.github.io/ai-inside-out/generative-media/gans/) |
| [l03_diffusion](l03_diffusion/) | Add noise, then learn to remove it. | [Diffusion](https://xfloki.github.io/ai-inside-out/generative-media/diffusion/) |
| [l04_latent_diffusion](l04_latent_diffusion/) | Latent diffusion, classifier-free guidance, flow matching and diffusion transformers. | [Latent diffusion and guidance](https://xfloki.github.io/ai-inside-out/generative-media/latent-diffusion/) |
| [l05_vision_language](l05_vision_language/) | ViT patches, CLIP and vision-language models. | [Vision and language](https://xfloki.github.io/ai-inside-out/generative-media/vision-language/) |
| [l06_audio](l06_audio/) | Spectrograms, speech recognition (Whisper) and speech synthesis. | [Audio](https://xfloki.github.io/ai-inside-out/generative-media/audio/) |
| [l07_video_and_world_models](l07_video_and_world_models/) | Video generation and world models, at overview level. | [Video and world models](https://xfloki.github.io/ai-inside-out/generative-media/video-and-world-models/) |

How models make and read images, sound and video. Lessons 1 to 4 lead from compressing an image to
generating one from a prompt. Lessons 5 to 7 connect images, audio and video with language.

```bash
uv run pytest lessons/m09_generative_media      # every test of the module, offline
```
