package core

import "testing"

func TestAPI21DoesNotOfferOfficialUpdates(t *testing.T) {
	fakeRelease(t, "0.4.99", "mydouyin-tv-0.4.99-universal.apk", "mydouyin-tv-api22-0.4.99-universal.apk")
	c := startCore(t, Config{AppVersion: "0.4.23-tv-api21"})
	var u TVUpdate
	if status := call(t, c, "GET", "/api/v1/update?abis=armeabi-v7a", nil, &u); status != 200 {
		t.Fatalf("status = %d", status)
	}
	if u.Newer || u.Asset != "" || u.Current != "0.4.23" || u.Latest != "0.4.23" {
		t.Fatalf("custom API21 build must not offer incompatible official APKs: %+v", u)
	}
}
