package gobench

import (
	"fmt"
	"testing"

	"github.com/stretchr/testify/require"
	gwapiv1 "sigs.k8s.io/gateway-api/apis/v1"

	egv1a1 "github.com/envoyproxy/gateway/api/v1alpha1"
	"github.com/envoyproxy/gateway/internal/cmd/egctl"
	"github.com/envoyproxy/gateway/internal/gatewayapi/resource"
)

func BenchmarkZGatewayPolicy(b *testing.B) {
	for _, count := range []int{100, 1000, 3000} {
		for _, mode := range []string{"timeout", "adaptive"} {
			b.Run(fmt.Sprintf("routes=%d/%s", count, mode), func(b *testing.B) {
				rs := backendTrafficPolicyResources(count)
				p := rs.BackendTrafficPolicies[0]
				p.Spec.TargetRefs = []gwapiv1.LocalPolicyTargetReferenceWithSectionName{{LocalPolicyTargetReference: gwapiv1.LocalPolicyTargetReference{
					Group: gwapiv1.GroupName, Kind: resource.KindGateway, Name: "gateway",
				}}}
				if mode == "adaptive" {
					p.Spec.AdaptiveConcurrency = &egv1a1.AdaptiveConcurrency{}
				}
				rs.BackendTrafficPolicies = []*egv1a1.BackendTrafficPolicy{p}
				opts := &egctl.TranslationOptions{}
				out, err := egctl.TranslateGatewayAPIToXds("default", "cluster.local", "listener", rs.DeepCopy(), opts)
				require.NoError(b, err)
				size := len(fmt.Sprint(out))
				b.ReportAllocs()
				for b.Loop() {
					if _, err := egctl.TranslateGatewayAPIToXds("default", "cluster.local", "all", rs.DeepCopy(), opts); err != nil {
						b.Fatal(err)
					}
				}
				b.ReportMetric(float64(size), "listener-chars")
			})
		}
	}
}
