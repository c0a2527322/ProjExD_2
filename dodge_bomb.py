import os, sys, random, time, math
import pygame as pg


WIDTH, HEIGHT = 1100, 650
DELTA = {
    pg.K_UP: (0, -5),
    pg.K_DOWN: (0, +5),
    pg.K_LEFT: (-5, 0),
    pg.K_RIGHT: (+5, 0),
}
os.chdir(os.path.dirname(os.path.abspath(__file__)))

def check_bound(rct) -> tuple[bool, bool]:
    """
    オブジェクトが画面内か画面外かを判定し，真理値タプルを返す
    引数 rct：こうかとんRect，または爆弾Rect
    戻り値：タプル（横方向判定結果，縦方向判定結果）
    画面内ならTrue，画面外ならFalse
    """
    yoko, tate = True, True
    if rct.left < 0 or WIDTH < rct.right:  # 横方向のはみ出し判定
        yoko = False
    if rct.top < 0 or HEIGHT < rct.bottom:  # 縦方向のはみ出し判定
        tate = False
    return yoko, tate


def game_over(screen: pg.Surface) -> None:
    """
    ゲームオーバー画面（ブラックアウト，文字，泣きこうかとん）を5秒間表示する
    引数 screen：描画対象の画面Surface
    戻り値：なし
    """
    # 画面を半透明の黒で覆うSurfaceを作成
    go_img = pg.Surface((WIDTH, HEIGHT))
    go_img.set_alpha(200)
    go_img.fill((0, 0, 0))

    # 「Game Over」のテキストを画面中央に配置
    go_font = pg.font.Font(None, 80)
    go_text = go_font.render("Game Over", True, (255, 255, 255))
    go_text_rct = go_text.get_rect(center=(WIDTH // 2, HEIGHT // 2))

    # 泣いているこうかとんをテキストの左右に配置
    go_kk_img = pg.transform.rotozoom(pg.image.load("fig/8.png"), 0, 1.0)
    margin = 20
    left_kk_rct = go_kk_img.get_rect(
        right=go_text_rct.left - margin, centery=HEIGHT // 2
    )
    right_kk_rct = go_kk_img.get_rect(
        left=go_text_rct.right + margin, centery=HEIGHT // 2
    )

    # ゲームオーバー画面を描画して5秒間停止
    screen.blit(go_img, (0, 0))
    screen.blit(go_text, go_text_rct)
    screen.blit(go_kk_img, left_kk_rct)
    screen.blit(go_kk_img, right_kk_rct)
    pg.display.update()
    time.sleep(5)


def init_bb_imgs() -> tuple[list[pg.Surface], list[int]]:
    """
    10段階に拡大する爆弾Surfaceのリストと加速度のリストを生成して返す
    引数：なし
    戻り値：タプル（爆弾Surfaceのリスト，加速度のリスト）
    """
    bb_imgs = []
    bb_accs = [a for a in range(1, 11)]

    # 半径10〜100まで10段階の爆弾Surfaceを生成
    for r in range(1, 11):
        bb_img = pg.Surface((20 * r, 20 * r))
        pg.draw.circle(bb_img, (255, 0, 0), (10 * r, 10 * r), 10 * r)
        bb_img.set_colorkey((0, 0, 0))  # 黒い背景部分を透過
        bb_imgs.append(bb_img)
    return bb_imgs, bb_accs


def get_kk_imgs() -> dict[tuple[int, int], pg.Surface]:
    """
    移動量の合計値タプルに対応する向きのこうかとん画像辞書を返す
    引数：なし
    戻り値：辞書（キー：移動量タプル，値：向きに合わせた画像Surface）
    """
    kk_img = pg.image.load("fig/3.png")  # 左向きの元画像
    kk_img_r = pg.transform.flip(kk_img, True, False)  # 右向きに左右反転

    kk_dict = {
        (0, 0): pg.transform.rotozoom(kk_img, 0, 1.0),  # 押下なし
        (+5, 0): pg.transform.rotozoom(kk_img_r, 0, 1.0),  # 右
        (+5, -5): pg.transform.rotozoom(kk_img_r, 45, 1.0),  # 右上
        (0, -5): pg.transform.rotozoom(kk_img_r, 90, 1.0),  # 上
        (-5, -5): pg.transform.rotozoom(kk_img, -45, 1.0),  # 左上
        (-5, 0): pg.transform.rotozoom(kk_img, 0, 1.0),  # 左
        (-5, +5): pg.transform.rotozoom(kk_img, 45, 1.0),  # 左下
        (0, +5): pg.transform.rotozoom(kk_img_r, -90, 1.0),  # 下
        (+5, +5): pg.transform.rotozoom(kk_img_r, -45, 1.0),  # 右下
    }
    return kk_dict


def calc_orientation(
    org: pg.Rect,
    dst: pg.Rect,
    current_xy: tuple[float, float]
) -> tuple[float, float]:
    """
    orgから見てdstがある方向ベクトルを算出し，ノルムが√50になるよう正規化して返す
    距離が300未満の場合は慣性としてcurrent_xyをそのまま返す
    引数1 org：移動元（爆弾）のRect
    引数2 dst：移動先（こうかとん）のRect
    引数3 current_xy：現在の移動方向ベクトル（vx, vy）
    戻り値：正規化後の方向ベクトル，またはcurrent_xyのタプル（vx, vy）
    """
    dx = dst.centerx - org.centerx
    dy = dst.centery - org.centery
    norm = math.sqrt(dx ** 2 + dy ** 2)

    # 近づきすぎた場合は急追従を避けるため現在の方向を維持
    if norm < 300:
        return current_xy

    # 速度ベクトルの大きさを√50（初期速度と同等）に正規化
    scale = math.sqrt(50) / norm
    return dx * scale, dy * scale


def main() -> None:
    """
    「逃げろ！こうかとん」のゲーム全体を制御するメイン関数

    画面・こうかとん・爆弾の初期化を行った後，メインループ内で以下を毎フレーム実行する．
    - 終了イベントの検知
    - 矢印キー入力に応じたこうかとんの移動・向き切り替え・画面内制限
    - こうかとんを追従し，時間経過で拡大・加速する爆弾の移動と画面端での反射
    - こうかとんと爆弾の衝突判定およびゲームオーバー画面の表示

    引数：なし
    戻り値：なし
    """
    # 画面・背景の初期化
    pg.display.set_caption("逃げろ！こうかとん")
    screen = pg.display.set_mode((WIDTH, HEIGHT))
    bg_img = pg.image.load("fig/pg_bg.jpg")

    # こうかとんの初期化
    kk_imgs = get_kk_imgs()
    kk_img = kk_imgs[(0, 0)]
    kk_rct = kk_img.get_rect()
    kk_rct.center = 300, 200

    # 爆弾の初期化（ランダム配置・拡大加速リスト生成）
    bb_imgs, bb_accs = init_bb_imgs()
    bb_img = bb_imgs[0]
    bb_rct = bb_img.get_rect()
    bb_rct.centerx = random.randint(0, WIDTH)
    bb_rct.centery = random.randint(0, HEIGHT)
    vx, vy = +5, +5

    clock = pg.time.Clock()
    tmr = 0

    while True:
        # 終了イベントの確認
        for event in pg.event.get():
            if event.type == pg.QUIT:
                return
        screen.blit(bg_img, [0, 0])

        # 押下キーに応じたこうかとんの移動と向き変更
        key_lst = pg.key.get_pressed()
        sum_mv = [0, 0]
        for k, mv in DELTA.items():
            if key_lst[k]:
                sum_mv[0] += mv[0]
                sum_mv[1] += mv[1]
        kk_rct.move_ip(sum_mv)
        kk_img = kk_imgs[tuple(sum_mv)]
        if check_bound(kk_rct) != (True, True):  # 画面外に出た場合は移動を取り消す
            kk_rct.move_ip(-sum_mv[0], -sum_mv[1])
        screen.blit(kk_img, kk_rct)

        # 追従方向・時間経過に応じた爆弾の拡大と加速
        vx, vy = calc_orientation(bb_rct, kk_rct, (vx, vy))
        idx = min(tmr // 500, 9)
        avx = vx * bb_accs[idx]
        avy = vy * bb_accs[idx]
        bb_img = bb_imgs[idx]
        bb_rct.width = bb_img.get_rect().width
        bb_rct.height = bb_img.get_rect().height

        # 爆弾の移動と画面端での反射処理
        bb_rct.move_ip(avx, avy)
        yoko, tate = check_bound(bb_rct)
        if not yoko:  # 横方向にはみ出た場合は反転して画面内に戻す
            vx *= -1
            bb_rct.move_ip(-avx, 0)
        if not tate:  # 縦方向にはみ出た場合は反転して画面内に戻す
            vy *= -1
            bb_rct.move_ip(0, -avy)
        screen.blit(bb_img, bb_rct)

        # こうかとんと爆弾の衝突判定
        if kk_rct.colliderect(bb_rct):
            game_over(screen)
            return

        pg.display.update()
        tmr += 1
        clock.tick(50)


if __name__ == "__main__":
    pg.init()
    main()
    pg.quit()
    sys.exit()
