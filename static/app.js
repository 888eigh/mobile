const socket = typeof io === 'function' ? io() : null;
const form = document.getElementById('message-form');
const statusLine = document.getElementById('status');
const recent = document.getElementById('recent-messages');
const emptyState = document.getElementById('empty-state');
const displayMessage = document.getElementById('display-message');
const screenState = document.getElementById('screen-state');
let hideTimer;

function safeText(tag, text, className) {
  const node = document.createElement(tag);
  node.textContent = text;
  if (className) node.className = className;
  return node;
}
function addRecent(message) {
  if (!recent) return;
  const item = document.createElement('li');
  item.append(safeText('strong', message.name), safeText('span', message.body), safeText('time', message.created_at));
  recent.prepend(item);
  while (recent.children.length > 8) recent.lastElementChild.remove();
}
function showMessage(message) {
  if (!displayMessage) return;
  emptyState.classList.add('hidden');
  displayMessage.classList.remove('hidden');
  document.getElementById('display-name').textContent = message.name;
  document.getElementById('display-body').textContent = message.body;
  document.getElementById('display-time').textContent = message.created_at || '';
  clearTimeout(hideTimer);
  hideTimer = setTimeout(() => {
    displayMessage.classList.add('hidden');
    emptyState.classList.remove('hidden');
  }, 18000);
}
if (socket) {
  socket.on('connect', () => { if (screenState) screenState.textContent = '实时连接正常'; });
  socket.on('disconnect', () => { if (screenState) screenState.textContent = '连接中断，正在重连…'; });
  socket.on('new_message', (message) => { addRecent(message); showMessage(message); });
  socket.on('message_error', (data) => { if (statusLine) statusLine.textContent = data.error; });
  socket.on('display_state', (data) => {
    if (!screenState) return;
    screenState.textContent = data.open ? '当前展示中' : '已到计划关闭时段';
    document.body.classList.toggle('screen-closed', !data.open);
  });
  socket.on('reminder', (data) => {
    const banner = document.getElementById('reminder-banner');
    if (banner) {
      banner.textContent = `定时提醒 · ${data.at}　${data.body}`;
      banner.classList.remove('hidden');
      setTimeout(() => banner.classList.add('hidden'), 15000);
    }
  });
}
if (form && socket) {
  form.addEventListener('submit', (event) => {
    event.preventDefault();
    const body = document.getElementById('body').value.trim();
    if (!body) return;
    socket.emit('send_message', {name: document.getElementById('name').value.trim(), body});
    document.getElementById('body').value = '';
    statusLine.textContent = '消息已发送';
  });
}
