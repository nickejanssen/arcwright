---
name: kb-contribute
tier: small
---

# kb-contribute

Draft a new knowledge-base document with valid front matter.

## Fixed sequence

1. `kb_list` the target namespace to check nothing already covers this.
2. Draft the document: complete front matter (`id`, `namespace`, `title`,
   `owner`, `status`, `review_by`, `sensitivity`, `source`, `tags`,
   `supersedes`), then the body.
3. Every factual claim in the body cites a source — another document id or an
   external `source_url`.
4. Open it as a pull request. Never write directly to the knowledge base.
