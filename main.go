// shedbench measures how overload-protection strategies behave when a
// service is pushed past its capacity.
//
//	shedbench run   -guard NAME -phases ...   one measured run (starts its own server)
//	shedbench serve -guard NAME               the service on its own
//	shedbench guards                          list strategy names
package main

import (
	"fmt"
	"os"
	"time"

	"golang.org/x/time/rate"
)

var guardNames = []string{"none", "static", "ratelimit", "aimd-ref",
	"gcl-vegas", "gcl-gradient2", "gcl-aimd", "failsafe", "codel"}

func newGuard(name string, workers int, capacity float64, slo time.Duration) Guard {
	switch name {
	case "none":
		return noGuard{}
	case "static":
		return &staticGuard{limit: int64(4 * workers)}
	case "ratelimit":
		return &rateGuard{l: rate.NewLimiter(rate.Limit(capacity), 4*workers)}
	case "aimd-ref":
		return &aimdRef{limit: float64(workers), lo: 1, hi: 1000, slo: slo}
	case "gcl-vegas":
		return gclVegas()
	case "gcl-gradient2":
		return gclGradient2()
	case "gcl-aimd":
		return gclAIMD()
	case "gcl-aimd-fastwin":
		return gclAIMDFastWindow()
	case "failsafe":
		return newFailsafe()
	case "codel":
		return newCodel(workers)
	}
	return nil
}

func main() {
	if len(os.Args) < 2 {
		fmt.Fprintln(os.Stderr, "usage: shedbench run|serve|guards [flags]")
		os.Exit(2)
	}
	switch os.Args[1] {
	case "run":
		runMain(os.Args[2:])
	case "serve":
		serveMain(os.Args[2:])
	case "guards":
		for _, n := range guardNames {
			fmt.Println(n)
		}
	default:
		fmt.Fprintf(os.Stderr, "unknown command %q\n", os.Args[1])
		os.Exit(2)
	}
}
