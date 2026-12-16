(() => {
  const title = document.title;
  const waiting = document.getElementById('wait');
  async function check() {
    try {
      const status = await (await fetch('/status', {cache: 'no-store'})).json();
      if (status.version && status.version !== window.VPA_VERSION) return location.reload();
      const error = status.phase === 'error';
      document.title = error ? 'Lỗi cập nhật · ' + title : title;
      if (waiting) waiting.textContent = error
        ? 'Chưa thể dựng kho. Xem data/processed/dashboard/pipeline.log. Hệ thống sẽ tự thử lại.'
        : 'Đang dựng kho dữ liệu… Trang sẽ tự cập nhật khi hoàn tất.';
    } catch {
      document.title = 'Mất kết nối · ' + title;
    }
    setTimeout(check, waiting ? 2000 : 10000);
  }
  check();
})();
