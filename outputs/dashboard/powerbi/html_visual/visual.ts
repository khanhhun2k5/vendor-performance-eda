import powerbi from "powerbi-visuals-api";
import { mountDashboard } from "../generated/dashboard";

export class Visual implements powerbi.extensibility.visual.IVisual {
    private readonly options: powerbi.extensibility.visual.VisualConstructorOptions;
    private readonly lifetime = new AbortController();
    private ready?: Promise<void>;

    constructor(options?: powerbi.extensibility.visual.VisualConstructorOptions) {
        if (!options) throw new Error("Thiếu cấu hình Power BI visual.");
        this.options = options;
    }

    update(options: powerbi.extensibility.visual.VisualUpdateOptions): void {
        const { element, host } = this.options;
        if (options.viewport.width <= 0 || options.viewport.height <= 0) return;

        host.eventService.renderingStarted(options);
        this.ready ??= mountDashboard(element, this.lifetime.signal, async (name: string, csv: string) => {
            const download = host.downloadService;
            return await download.exportVisualsContent(csv, name, "csv", "Dữ liệu dashboard VPA");
        });
        this.ready.then(
            () => host.eventService.renderingFinished(options),
            (error: Error) => {
                if (this.lifetime.signal.aborted) return;
                element.shadowRoot?.replaceChildren();
                const message = document.createElement("p");
                message.textContent = "Không mở được dashboard VPA.";
                element.shadowRoot?.append(message);
                host.eventService.renderingFailed(options, error.message);
            },
        );
    }

    destroy(): void {
        this.lifetime.abort();
    }

    getFormattingModel(): powerbi.visuals.FormattingModel {
        return { cards: [] };
    }
}
