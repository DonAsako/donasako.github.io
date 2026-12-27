# donasako.github.io

My personal site and security blog, built from Markdown and LaTeX by a small Python generator.

## Usage

Requires [uv](https://docs.astral.sh/uv/) and [just](https://just.systems/).

```sh
just install  # install dependencies and git hooks
just serve    # build and serve on http://localhost:8000
just check    # run the linters
just test     # run the tests
```

Write articles in `content/articles/<slug>/article.md` and put their images in the same folder.
When you revise an article, add `updated: YYYY-MM-DD` to its front matter.

## License

- Code: [GPL-3.0](LICENSE)
- Content in `content/`: © DonAsako, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- Fonts in `static/fonts/`: SIL Open Font License, with the license files in the same folder
