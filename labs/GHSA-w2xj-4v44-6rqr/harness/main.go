// vuln-anatomy lab harness: calls plumber's include:local resolver directly (issue 2).
package main

import (
	"fmt"
	"os"

	"github.com/getplumber/plumber/gitlab"
)

func main() {
	repo := os.Args[1]
	ci, _ := os.ReadFile(repo + "/.gitlab-ci.yml")
	out, err := gitlab.ResolveLocalIncludes(ci, repo)
	fmt.Printf("err=%v\n---merged config---\n%s\n", err, out)
}
