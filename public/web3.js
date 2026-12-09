// Rift Breaker, optional web3 build only (open with ?web3 or set window.RIFT_WEB3 = true). The store build never loads this file.
// Solana devnet sign-in (a signed message, no transaction), the cosmetic Harvest skiff and a free receipt after each boss.
window.RiftWeb3 = function (X) {
  const { save, rb, persist, toast, track, show, $ } = X;
  X.SKINS.push({ id: 'ledger', n: 'Harvest skiff', top: '#e3b95c', body: ['#2a3a44', '#12161d'], price: null, wallet: 1 });
  $('wallet').innerHTML = '<div class="panel" role="dialog" aria-modal="true" aria-label="Wallet"><button class="btn x" data-close aria-label="Close">✕</button>' +
    '<h2 class="st">Wallet</h2><p id="wStat">No wallet connected.</p><div class="row"><button class="btn tide" id="wConn">Connect Solana wallet</button><button class="btn go" id="wSign" disabled>Sign in</button></div>' +
    '<p style="font-size:13px;color:var(--muted);margin-top:14px">Sign in with a Solana wallet to get the Harvest skiff and sign a free Ledger receipt after each boss. Devnet test: signing costs nothing, sends no transaction and moves no money.</p></div>';
  const pl = $('pRel').parentNode, wb = document.createElement('button'); wb.className = 'btn tide'; wb.id = 'walB'; wb.textContent = 'Wallet sign-in'; pl.appendChild(wb);
  const wp = document.createElement('p'); wp.className = 'buy'; wp.id = 'pWal'; wp.textContent = 'Optional. Sign in on Solana devnet to get the Harvest skiff. It costs nothing and sends no transaction.'; pl.after(wp);
  let signed = !!save.signed && save.signed === save.wallet; const B58 = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz';
  function b58(u) { let d = [0]; for (const b of u) { let c = b; for (let j = 0; j < d.length; j++) { c += d[j] << 8; d[j] = c % 58; c = c / 58 | 0 } while (c) { d.push(c % 58); c = c / 58 | 0 } } let s = ''; for (const b of u) { if (b) break; s += '1' } for (let i = d.length - 1; i >= 0; i--)s += B58[d[i]]; return s }
  const prov = () => (window.phantom && window.phantom.solana) || window.solflare || window.backpack || window.solana || null;
  function wRender() { $('wStat').textContent = save.wallet ? 'Connected: ' + save.wallet.slice(0, 4) + '…' + save.wallet.slice(-4) + (signed ? '. Signed in.' : '') : 'No wallet connected.'; $('wSign').disabled = !save.wallet }
  wb.onclick = () => { wRender(); show('wallet') };
  $('wConn').onclick = async () => { const p = prov(); if (!p) { $('wStat').textContent = 'No Solana wallet found. Open the game in a browser with Phantom, Solflare or Backpack.'; return }
    try { const r = await p.connect(); save.wallet = (r && r.publicKey || p.publicKey).toString(); persist(); wRender(); track('wallet_connected') } catch (e) { $('wStat').textContent = 'Connection was cancelled.' } };
  $('wSign').onclick = async () => { const p = prov(); if (!p || !save.wallet) return; const nonce = b58(crypto.getRandomValues(new Uint8Array(8)));
    const m = 'Rift Breaker wants you to sign in with your Solana account:\n' + save.wallet + '\n\nSign in on Solana devnet. This request costs nothing and sends no transaction.\n\nChain: devnet\nNonce: ' + nonce + '\nIssued At: ' + new Date().toISOString();
    try { await p.signMessage(new TextEncoder().encode(m), 'utf8'); signed = true; save.signed = save.wallet; if (!rb.skins.includes('ledger')) { rb.skins.push('ledger'); toast('Harvest skiff unlocked', '#e3b95c', 'Find it in the workshop.', 1) } persist(); wRender(); track('wallet_signed_in') } catch (e) { $('wStat').textContent = 'Signing was cancelled.' } };
  async function receipt() { const p = prov(), G = X.G(); if (!p || !save.wallet) { toast('Connect a wallet first', '#4fd6c8'); return } const W = G.W, k = G.card || {};
    const m = 'Ledger receipt: ' + W.n + ' cleared, ' + (k.stars || 0) + ' stars.\nWallet: ' + save.wallet + '\nSolana devnet. This signature costs nothing and sends no transaction.\nIssued At: ' + new Date().toISOString();
    try { const r = await p.signMessage(new TextEncoder().encode(m), 'utf8'); const sig = b58(new Uint8Array((r && r.signature) || r || [])); rb.receipts = rb.receipts || {}; rb.receipts[W.n] = { stars: k.stars || 0, sig: sig.slice(0, 16) }; persist();
      track('ledger_receipt', { world: W.n }); toast('Receipt signed', '#4fd6c8', 'The registry logged ' + W.n + '.', 1); const b = $('msgP').querySelector('[data-a=receipt]'); if (b) { b.disabled = true; b.textContent = 'Receipt signed' } } catch (e) { toast('Signing was cancelled', '#9aa1ad') } }
  return { receipt, profile() { } };
};
