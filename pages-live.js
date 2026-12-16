async function checkDashboardVersion() {
  try {
    const response = await fetch('version.json?t=' + Date.now(), {cache: 'no-store'});
    if (!response.ok) return;
    const {version} = await response.json();
    if (!version || version === window.VPA_VERSION) return;
    const url = new URL(location.href);
    if (url.searchParams.get('v') === version) return;
    url.searchParams.set('v', version);
    location.replace(url);
  } catch { /* Giữ trang hiện tại và kiểm tra lại. */ }
}
setInterval(checkDashboardVersion, 60000);
