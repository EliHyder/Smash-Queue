from collections import deque
from kivy.app import App
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup
from kivy.graphics import Color, RoundedRectangle
from kivy.utils import get_color_from_hex
import copy

class StyledBox(BoxLayout):
    """Auxiliar para desenhar fundos com cor sólida e bordas arredondadas."""
    def __init__(self, bg_color=None, radius=10, **kwargs):
        super().__init__(**kwargs)
        self.bg_color = bg_color or get_color_from_hex("#252530")
        self.radius = radius
        with self.canvas.before:
            Color(*self.bg_color)
            self.rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[self.radius])
        self.bind(pos=self.update_rect, size=self.update_rect)

    def update_rect(self, *args):
        self.rect.pos = self.pos
        self.rect.size = self.size


class SmashQueueApp(App):
    def build(self):
        self.title = "Smash Queue"
        self.waiting = deque()
        self.players = set()
        self.player_a = None
        self.player_b = None
        self.winner_streak = 0
        self.last_winner = None
        self.history = []
        
        # Pilha para salvar o histórico de estados e permitir o "Desfazer"
        self.undo_stack = []

        from kivy.core.window import Window
        Window.clearcolor = get_color_from_hex("#121216")

        root = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(12))

        # Título Estilizado
        title = Label(
            text="[b]🔥 SMASH BROS QUEUE 🔥[/b]",
            markup=True,
            font_size="24sp",
            color=get_color_from_hex("#FF3366"),
            size_hint_y=None,
            height=dp(40),
            halign="center",
        )
        root.add_widget(title)

        # Bloco de Adicionar Jogador
        add_row = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(8))
        self.name_input = TextInput(
            hint_text="Nome do desafiante...",
            multiline=False,
            size_hint_x=0.70,
            background_color=(0.18, 0.18, 0.24, 1),
            foreground_color=(1, 1, 1, 1),
            cursor_color=(1, 0.2, 0.4, 1),
            padding=[dp(12), dp(12), dp(12), dp(12)]
        )
        self.name_input.bind(on_text_validate=lambda *_: self.add_player())
        add_row.add_widget(self.name_input)

        add_button = Button(
            text="Adicionar",
            size_hint_x=0.30,
            background_normal="",
            background_color=get_color_from_hex("#2EC4B6"),
            color=(1, 1, 1, 1),
            bold=True
        )
        add_button.bind(on_release=lambda *_: self.add_player())
        add_row.add_widget(add_button)
        root.add_widget(add_row)

        # Painel da Partida Atual
        match_container = StyledBox(bg_color=get_color_from_hex("#1B1B22"), radius=14, orientation="vertical", size_hint_y=None, height=dp(110), padding=dp(10))
        self.match_label = Label(
            text="Adicione pelo menos dois jogadores.",
            markup=True,
            font_size="18sp",
            halign="center",
            valign="middle",
        )
        self.match_label.bind(size=self._fit_label)
        match_container.add_widget(self.match_label)
        root.add_widget(match_container)

        # Botões de Vitória
        result_row = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        self.win_a_button = Button(
            text="Vitória P1", disabled=True,
            background_normal="", background_color=get_color_from_hex("#E71D36"),
            color=(1,1,1,1), bold=True
        )
        self.win_a_button.bind(on_release=lambda *_: self.record_result(self.player_a))
        
        self.win_b_button = Button(
            text="Vitória P2", disabled=True,
            background_normal="", background_color=get_color_from_hex("#3A86FF"),
            color=(1,1,1,1), bold=True
        )
        self.win_b_button.bind(on_release=lambda *_: self.record_result(self.player_b))
        
        result_row.add_widget(self.win_a_button)
        result_row.add_widget(self.win_b_button)
        root.add_widget(result_row)

        # Botões de W.O.
        wo_row = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(10))
        self.wo_a_button = Button(
            text="W.O. P1", disabled=True,
            background_normal="", background_color=get_color_from_hex("#6c757d"),
            color=(1,1,1,1), font_size="12sp"
        )
        self.wo_a_button.bind(on_release=lambda *_: self.record_wo(self.player_a))

        self.wo_b_button = Button(
            text="W.O. P2", disabled=True,
            background_normal="", background_color=get_color_from_hex("#6c757d"),
            color=(1,1,1,1), font_size="12sp"
        )
        self.wo_b_button.bind(on_release=lambda *_: self.record_wo(self.player_b))

        wo_row.add_widget(self.wo_a_button)
        wo_row.add_widget(self.wo_b_button)
        root.add_widget(wo_row)

        # Streak
        self.streak_label = Label(
            text="Vitórias consecutivas: nenhuma",
            size_hint_y=None,
            height=dp(26),
            color=get_color_from_hex("#FF9F1C"),
            bold=True
        )
        root.add_widget(self.streak_label)

        # Cabeçalho da Fila e Gerenciamento
        queue_header_layout = BoxLayout(size_hint_y=None, height=dp(30), spacing=dp(8))
        queue_header_layout.add_widget(Label(
            text="[b]📋 FILA DE ESPERA[/b]",
            markup=True,
            color=get_color_from_hex("#ADB5BD"),
            halign="left"
        ))
        
        manage_button = Button(
            text="Gerenciar Jogadores",
            size_hint_x=None, width=dp(160),
            background_normal="", background_color=get_color_from_hex("#495057"),
            color=(1,1,1,1), font_size="12sp"
        )
        manage_button.bind(on_release=lambda *_: self.show_manage_popup())
        queue_header_layout.add_widget(manage_button)
        root.add_widget(queue_header_layout)

        # Lista de Espera (Scroll)
        self.queue_label = Label(
            text="A fila está vazia.",
            size_hint_y=None,
            halign="left",
            valign="top",
            color=(0.9, 0.9, 0.9, 1)
        )
        self.queue_label.bind(
            texture_size=lambda instance, size: setattr(instance, "height", size[1] + dp(16))
        )
        self.queue_label.bind(width=lambda instance, width: setattr(instance, "text_size", (width, None)))

        scroll = ScrollView(size_hint=(1, 1))
        scroll.add_widget(self.queue_label)
        root.add_widget(scroll)

        # Status
        self.status_label = Label(
            text="",
            size_hint_y=None,
            height=dp(34),
            color=get_color_from_hex("#2EC4B6"),
            bold=True
        )
        root.add_widget(self.status_label)

        # Barra Inferior (Incluindo o botão Desfazer)
        bottom = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(6))
        
        self.undo_button = Button(
            text="↩ Desfazer",
            background_normal="", background_color=get_color_from_hex("#D90429"),
            color=(1,1,1,1), disabled=True
        )
        self.undo_button.bind(on_release=lambda *_: self.undo_action())

        history_button = Button(
            text="Histórico",
            background_normal="", background_color=get_color_from_hex("#495057"),
            color=(1,1,1,1)
        )
        history_button.bind(on_release=lambda *_: self.show_history())
        
        reset_button = Button(
            text="Reiniciar",
            background_normal="", background_color=get_color_from_hex("#6c757d"),
            color=(1,1,1,1)
        )
        reset_button.bind(on_release=lambda *_: self.confirm_reset())
        
        bottom.add_widget(self.undo_button)
        bottom.add_widget(history_button)
        bottom.add_widget(reset_button)
        root.add_widget(bottom)

        self.refresh()
        return root

    @staticmethod
    def _fit_label(instance, size):
        instance.text_size = size

    def save_state(self):
        """Salva o estado atual na pilha antes de fazer qualquer alteração."""
        state = {
            "waiting": list(self.waiting),
            "players": set(self.players),
            "player_a": self.player_a,
            "player_b": self.player_b,
            "winner_streak": self.winner_streak,
            "last_winner": self.last_winner,
            "history": list(self.history),
            "status_text": self.status_label.text
        }
        self.undo_stack.append(state)
        self.undo_button.disabled = False

    def undo_action(self):
        """Retorna ao estado anterior salvo na pilha."""
        if not self.undo_stack:
            return

        state = self.undo_stack.pop()
        self.waiting = deque(state["waiting"])
        self.players = state["players"]
        self.player_a = state["player_a"]
        self.player_b = state["player_b"]
        self.winner_streak = state["winner_streak"]
        self.last_winner = state["last_winner"]
        self.history = state["history"]
        self.status_label.text = "Ação desfeita!"

        if not self.undo_stack:
            self.undo_button.disabled = True

        self.refresh()

    def add_player(self):
        name = self.name_input.text.strip()
        if not name:
            self.status_label.text = "Digite o nome de um jogador."
            return

        if name.casefold() in {p.casefold() for p in self.players}:
            self.status_label.text = "Já existe um jogador com esse nome."
            return

        self.save_state()
        self.players.add(name)
        self.waiting.append(name)
        self.name_input.text = ""
        self.status_label.text = f"{name} entrou na fila!"

        self.start_match_if_possible()
        self.refresh()

    def start_match_if_possible(self):
        if self.player_a is not None and self.player_b is None and self.waiting:
            self.player_b = self.waiting.popleft()
            return

        if self.player_b is not None and self.player_a is None and self.waiting:
            self.player_a = self.waiting.popleft()
            return

        if self.player_a is None and self.player_b is None and len(self.waiting) >= 2:
            self.player_a = self.waiting.popleft()
            self.player_b = self.waiting.popleft()
            self.winner_streak = 0
            self.last_winner = None

    def record_result(self, winner):
        if winner not in (self.player_a, self.player_b):
            return

        self.save_state()
        loser = self.player_b if winner == self.player_a else self.player_a
        self.history.append(f"{winner} venceu {loser}")

        if winner == self.last_winner:
            self.winner_streak += 1
        else:
            self.last_winner = winner
            self.winner_streak = 1

        if self.winner_streak >= 2:
            self.status_label.text = f"🔥 {winner} venceu 2 seguidas e saiu com {loser}!"
            self.waiting.append(loser)
            self.waiting.append(winner)

            self.player_a = None
            self.player_b = None
            self.last_winner = None
            self.winner_streak = 0
            self.start_match_if_possible()
        else:
            self.waiting.append(loser)
            if winner == self.player_a:
                self.player_b = self.waiting.popleft() if self.waiting else None
            else:
                self.player_a = self.waiting.popleft() if self.waiting else None

            self.status_label.text = f"👑 {winner} continua! {loser} foi para o fim da fila."

        self.refresh()

    def record_wo(self, leaver):
        if leaver not in (self.player_a, self.player_b):
            return

        self.save_state()
        winner = self.player_b if leaver == self.player_a else self.player_a
        self.history.append(f"{winner} venceu {leaver} por W.O.")

        self.status_label.text = f"⚠️ {leaver} deu W.O. e foi para o fim da fila. {winner} continua."

        self.waiting.append(leaver)
        self.winner_streak = 0
        self.last_winner = None

        if leaver == self.player_a:
            self.player_a = self.waiting.popleft() if self.waiting else None
        else:
            self.player_b = self.waiting.popleft() if self.waiting else None

        self.refresh()

    def show_manage_popup(self):
        content = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))
        content.add_widget(Label(text="Selecione um jogador para gerenciar:", size_hint_y=None, height=dp(30)))

        scroll_layout = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(5))
        scroll_layout.bind(minimum_height=scroll_layout.setter('height'))

        all_active_players = list(self.players)
        popup = Popup(title="Gerenciar Jogadores", content=content, size_hint=(0.9, 0.8))

        if not all_active_players:
            scroll_layout.add_widget(Label(text="Nenhum jogador cadastrado.", color=(0.8,0.8,0.8,1)))
        else:
            for p in all_active_players:
                row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
                
                lbl = Label(text=p, halign="left", valign="middle")
                lbl.bind(size=lambda instance, size: setattr(instance, "text_size", (size[0], size[1])))
                row.add_widget(lbl)

                btn_rename = Button(text="Renomear", size_hint_x=None, width=dp(90), background_normal="", background_color=get_color_from_hex("#3A86FF"))
                btn_rename.bind(on_release=lambda _, player=p, pop=popup: self.prompt_rename_player(player, pop))
                row.add_widget(btn_rename)

                btn_remove = Button(text="Remover", size_hint_x=None, width=dp(90), background_normal="", background_color=get_color_from_hex("#E71D36"))
                btn_remove.bind(on_release=lambda _, player=p, pop=popup: self.remove_player(player, pop))
                row.add_widget(btn_remove)

                scroll_layout.add_widget(row)

        scroll = ScrollView(size_hint=(1, 1))
        scroll.add_widget(scroll_layout)
        content.add_widget(scroll)

        close_btn = Button(text="Fechar", size_hint_y=None, height=dp(44), background_normal="", background_color=get_color_from_hex("#495057"))
        close_btn.bind(on_release=popup.dismiss)
        content.add_widget(close_btn)

        popup.open()

    def remove_player(self, player_name, parent_popup):
        parent_popup.dismiss()
        self.save_state()
        
        if player_name in self.players:
            self.players.remove(player_name)
        
        if player_name in self.waiting:
            self.waiting = deque([p for p in self.waiting if p != player_name])

        if self.player_a == player_name:
            self.player_a = None
            self.status_label.text = f"{player_name} saiu da mesa (removido)."
            self.start_match_if_possible()
        elif self.player_b == player_name:
            self.player_b = None
            self.status_label.text = f"{player_name} saiu da mesa (removido)."
            self.start_match_if_possible()
        else:
            self.status_label.text = f"{player_name} foi removido."

        self.refresh()

    def prompt_rename_player(self, old_name, parent_popup):
        parent_popup.dismiss()

        content = BoxLayout(orientation="vertical", padding=dp(15), spacing=dp(12))
        content.add_widget(Label(text=f"Novo nome para: [b]{old_name}[/b]", markup=True))

        new_name_input = TextInput(text=old_name, multiline=False, size_hint_y=None, height=dp(40))
        content.add_widget(new_name_input)

        buttons = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        btn_save = Button(text="Salvar", background_normal="", background_color=get_color_from_hex("#2EC4B6"))
        btn_cancel = Button(text="Cancelar", background_normal="", background_color=get_color_from_hex("#495057"))
        
        buttons.add_widget(btn_save)
        buttons.add_widget(btn_cancel)
        content.add_widget(buttons)

        popup = Popup(title="Renomear Jogador", content=content, size_hint=(0.8, 0.4))

        def save_name(*_):
            new_name = new_name_input.text.strip()
            if not new_name:
                return
            if new_name.casefold() in {p.casefold() for p in self.players if p != old_name}:
                return

            self.save_state()
            self.players.remove(old_name)
            self.players.add(new_name)
            self.waiting = deque([new_name if p == old_name else p for p in self.waiting])

            if self.player_a == old_name:
                self.player_a = new_name
            if self.player_b == old_name:
                self.player_b = new_name
            if self.last_winner == old_name:
                self.last_winner = new_name

            self.status_label.text = f"{old_name} renomeado para {new_name}."
            popup.dismiss()
            self.refresh()

        btn_save.bind(on_release=save_name)
        btn_cancel.bind(on_release=popup.dismiss)
        popup.open()

    def refresh(self):
        if self.player_a and self.player_b:
            self.match_label.text = (
                f"[b][color=#FF3366]{self.player_a}[/color][/b]  "
                f"[color=#CCCCCC]VS[/color]  "
                f"[b][color=#3A86FF]{self.player_b}[/color][/b]"
            )
            self.win_a_button.text = f"{self.player_a} Venceu"
            self.win_b_button.text = f"{self.player_b} Venceu"
            self.win_a_button.disabled = False
            self.win_b_button.disabled = False
            self.wo_a_button.disabled = False
            self.wo_b_button.disabled = False
        elif self.player_a or self.player_b:
            remaining = self.player_a or self.player_b
            self.match_label.text = (
                f"[b]{remaining}[/b]\n[color=#AAAAAA]Aguardando desafiante...[/color]"
            )
            self.win_a_button.disabled = True
            self.win_b_button.disabled = True
            self.wo_a_button.disabled = True
            self.wo_b_button.disabled = True
        else:
            self.match_label.text = "[color=#AAAAAA]Adicione pelo menos dois jogadores para começar.[/color]"
            self.win_a_button.disabled = True
            self.win_b_button.disabled = True
            self.wo_a_button.disabled = True
            self.wo_b_button.disabled = True

        if self.last_winner:
            self.streak_label.text = (
                f"Vitórias consecutivas de {self.last_winner}: {self.winner_streak}/2"
            )
        else:
            self.streak_label.text = "Vitórias consecutivas: nenhuma"

        if self.waiting:
            self.queue_label.text = "\n".join(
                f" {index}.  {name}" for index, name in enumerate(self.waiting, 1)
            )
        else:
            self.queue_label.text = "A fila está vazia."

        if not self.undo_stack:
            self.undo_button.disabled = True

    def show_history(self):
        content = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))
        history_text = "\n".join(self.history[-30:]) if self.history else "Nenhuma partida registrada."
        label = Label(text=history_text, halign="left", valign="top", color=(1,1,1,1))
        label.bind(width=lambda instance, width: setattr(instance, "text_size", (width, None)))
        scroll = ScrollView()
        scroll.add_widget(label)
        content.add_widget(scroll)

        close = Button(text="Fechar", size_hint_y=None, height=dp(44), background_normal="", background_color=get_color_from_hex("#E71D36"))
        content.add_widget(close)
        popup = Popup(title="Histórico de Partidas", content=content, size_hint=(0.88, 0.75))
        close.bind(on_release=popup.dismiss)
        popup.open()

    def confirm_reset(self):
        content = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(10))
        content.add_widget(Label(text="Isso apagará a fila e o histórico. Deseja continuar?", color=(1,1,1,1)))
        buttons = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        popup = Popup(title="Reiniciar Organizador", content=content, size_hint=(0.85, 0.35))
        yes = Button(text="Sim", background_normal="", background_color=get_color_from_hex("#E71D36"))
        no = Button(text="Cancelar", background_normal="", background_color=get_color_from_hex("#495057"))
        buttons.add_widget(yes)
        buttons.add_widget(no)
        content.add_widget(buttons)
        yes.bind(on_release=lambda *_: self.reset(popup))
        no.bind(on_release=popup.dismiss)
        popup.open()

    def reset(self, popup):
        self.undo_stack.clear()
        self.waiting.clear()
        self.players.clear()
        self.player_a = None
        self.player_b = None
        self.winner_streak = 0
        self.last_winner = None
        self.history.clear()
        self.status_label.text = "Organizador reiniciado."
        popup.dismiss()
        self.refresh()


if __name__ == "__main__":
    SmashQueueApp().run()