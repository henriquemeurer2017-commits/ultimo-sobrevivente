package io.github.ultimosobrevivente;

import android.Manifest;
import android.app.Activity;
import android.app.AlertDialog;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.os.Build;
import android.os.Bundle;
import android.view.View;
import android.view.Window;
import android.view.WindowManager;
import android.webkit.PermissionRequest;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

/**
 * App do Ultimo Sobrevivente.
 * Abre o jogo do site dentro do app, em tela cheia e deitado (sem a barra do navegador).
 * Como o jogo vem do site, o app atualiza sozinho toda vez que o jogo muda.
 */
public class MainActivity extends Activity {
    private static final String ENDERECO = "https://henriquemeurer2017-commits.github.io/ultimo-sobrevivente/";
    private static final int PEDIDO_MIC = 7;

    private WebView web;
    private PermissionRequest pedidoMicPendente;

    @Override
    protected void onCreate(Bundle salvo) {
        super.onCreate(salvo);
        requestWindowFeature(Window.FEATURE_NO_TITLE);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_FULLSCREEN | WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        if (Build.VERSION.SDK_INT >= 28) {  // usa a tela inteira, ate em volta da camera
            getWindow().getAttributes().layoutInDisplayCutoutMode =
                    WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES;
        }

        web = new WebView(this);
        web.setBackgroundColor(Color.BLACK);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);           // guarda os mundos salvos e o seu nome
        s.setDatabaseEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);  // sons do jogo
        s.setLoadWithOverviewMode(true);
        s.setUseWideViewPort(true);
        s.setSupportZoom(false);
        s.setBuiltInZoomControls(false);
        s.setDisplayZoomControls(false);
        s.setCacheMode(WebSettings.LOAD_DEFAULT);
        // o site sabe que esta dentro do app (assim nao mostra o aviso "Instale o jogo")
        s.setUserAgentString(s.getUserAgentString() + " UltimoSobreviventeApp/1.0");

        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                return false;  // tudo abre dentro do app
            }
        });
        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public void onPermissionRequest(final PermissionRequest pedido) {
                // o jogo pediu o microfone (botao do microfone no jogar junto)
                runOnUiThread(new Runnable() {
                    @Override
                    public void run() {
                        boolean querMic = false;
                        for (String r : pedido.getResources()) {
                            if (PermissionRequest.RESOURCE_AUDIO_CAPTURE.equals(r)) querMic = true;
                        }
                        if (!querMic) {
                            pedido.deny();
                            return;
                        }
                        if (temMic()) {
                            pedido.grant(new String[]{PermissionRequest.RESOURCE_AUDIO_CAPTURE});
                        } else {
                            pedidoMicPendente = pedido;
                            requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO}, PEDIDO_MIC);
                        }
                    }
                });
            }
        });

        setContentView(web);
        telaCheia();
        if (salvo != null) {
            web.restoreState(salvo);
        } else {
            web.loadUrl(ENDERECO);
        }
    }

    private boolean temMic() {
        return checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED;
    }

    @Override
    public void onRequestPermissionsResult(int codigo, String[] perms, int[] res) {
        if (codigo == PEDIDO_MIC && pedidoMicPendente != null) {
            if (res.length > 0 && res[0] == PackageManager.PERMISSION_GRANTED) {
                pedidoMicPendente.grant(new String[]{PermissionRequest.RESOURCE_AUDIO_CAPTURE});
            } else {
                pedidoMicPendente.deny();
            }
            pedidoMicPendente = null;
        }
    }

    @SuppressWarnings("deprecation")
    private void telaCheia() {
        // some com a barra de cima e os botoes de baixo do Android (volta deslizando o dedo da borda)
        web.setSystemUiVisibility(
                View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
                        | View.SYSTEM_UI_FLAG_FULLSCREEN
                        | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                        | View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                        | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
                        | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN);
    }

    @Override
    public void onWindowFocusChanged(boolean foco) {
        super.onWindowFocusChanged(foco);
        if (foco) telaCheia();
    }

    @Override
    protected void onSaveInstanceState(Bundle saida) {
        super.onSaveInstanceState(saida);
        web.saveState(saida);
    }

    @Override
    protected void onPause() {
        super.onPause();
        web.onPause();  // o jogo para quando o app sai da tela (economiza bateria)
    }

    @Override
    protected void onResume() {
        super.onResume();
        web.onResume();
        telaCheia();
    }

    @Override
    public void onBackPressed() {
        // botao "voltar" do Android: pergunta antes de fechar (para nao sair sem querer no meio do jogo)
        new AlertDialog.Builder(this)
                .setMessage("Sair do Último Sobrevivente?")
                .setPositiveButton("Sair", (d, w) -> finish())
                .setNegativeButton("Continuar jogando", null)
                .show();
    }

    @Override
    protected void onDestroy() {
        if (web != null) web.destroy();
        super.onDestroy();
    }
}
